#!/usr/bin/env bash
# Phase 2: deploy to AWS from this PC (profile `deployer`, ap-southeast-2), run the cloud tests and capture proof.
# terraform apply -> images to ECR -> kubeconfig -> NGINX ingress (one ELB) -> Fluent Bit (CloudWatch, IRSA)
# -> Helm (RDS, real S3, secrets from Secrets Manager via IRSA) -> headline, Playwright, Lighthouse against the ingress.
# Run scripts/destroy.sh right after.
set -euo pipefail
source "$(dirname "$0")/lib.sh"
cd "$ROOT"
ensure_env
export AWS_PROFILE=deployer AWS_REGION=ap-southeast-2 AWS_DEFAULT_REGION=ap-southeast-2
export KUBECONFIG="$(cygpath -m "$LOCAL/kubeconfig-eks" 2>/dev/null || echo "$LOCAL/kubeconfig-eks")"
TF="terraform -chdir=infra"
OUT="$ROOT/proof/phase2-cloud"
mkdir -p "$OUT/logs" "$OUT/tests" "$OUT/screenshots"

echo "== identity"
aws sts get-caller-identity --query Arn --output text | redact
grep -q '^Cloud window: started' PROGRESS.md || sed -i "s/^Cloud window: .*/Cloud window: started $(date -u +%FT%TZ) (first terraform apply)/" PROGRESS.md

echo "== 1. terraform apply"
$TF init -input=false >/dev/null
$TF apply -input=false -auto-approve | tail -3

REGISTRY=$($TF output -raw ecr_registry)
echo "== 2. images -> ECR"
aws ecr get-login-password | docker login --username AWS --password-stdin "$REGISTRY" >/dev/null
for img in py web; do
  docker image inspect "python-payroll-api-suite/$img:dev" >/dev/null 2>&1 || $COMPOSE build
  REPO=$($TF output -raw "ecr_$img")
  docker tag "python-payroll-api-suite/$img:dev" "$REPO:cloud"
  docker push -q "$REPO:cloud" | redact
done

echo "== 3. kubeconfig, NGINX ingress controller (classic ELB)"
aws eks update-kubeconfig --name "$($TF output -raw cluster_name)" --kubeconfig "$KUBECONFIG" >/dev/null
kubectl wait --for=condition=Ready nodes --all --timeout=600s
helm repo add ingress-nginx https://kubernetes.github.io/ingress-nginx >/dev/null 2>&1
helm repo add eks https://aws.github.io/eks-charts >/dev/null 2>&1
helm repo update ingress-nginx eks >/dev/null 2>&1
helm upgrade --install ingress-nginx ingress-nginx/ingress-nginx --version 4.15.1 -n ingress-nginx --create-namespace \
  --set controller.service.type=LoadBalancer --set controller.admissionWebhooks.enabled=false \
  --set controller.resources.requests.cpu=50m --set controller.resources.requests.memory=96Mi \
  --wait --timeout 10m | grep -E "STATUS"
LB=""
for _ in $(seq 1 60); do
  LB=$(kubectl -n ingress-nginx get svc ingress-nginx-controller -o jsonpath='{.status.loadBalancer.ingress[0].hostname}' 2>/dev/null || true)
  [ -n "$LB" ] && break
  sleep 10
done
[ -n "$LB" ] || { echo "load balancer hostname never appeared" >&2; exit 1; }
export BASE_URL="http://$LB"
echo "$BASE_URL" >"$LOCAL/cloud-base-url"

echo "== 4. Fluent Bit -> CloudWatch Logs (IRSA)"
# MSYS_NO_PATHCONV: Git Bash would turn the log group name (/aws/...) into a Windows path
MSYS_NO_PATHCONV=1 helm upgrade --install fluent-bit eks/aws-for-fluent-bit --version 0.2.1 -n amazon-cloudwatch --create-namespace \
  --set serviceAccount.name=fluent-bit --set serviceAccount.annotations."eks\.amazonaws\.com/role-arn"="$($TF output -raw fluent_bit_role_arn)" \
  --set cloudWatchLogs.enabled=true --set cloudWatchLogs.region=ap-southeast-2 --set cloudWatchLogs.autoCreateGroup=false \
  --set cloudWatchLogs.logGroupName="$($TF output -raw log_group)" --set cloudWatchLogs.logStreamPrefix=pod- \
  --set cloudWatch.enabled=false --set firehose.enabled=false --set kinesis.enabled=false --set elasticsearch.enabled=false \
  --wait --timeout 5m | grep -E "STATUS"

echo "== 5. helm: payroll-suite (RDS, S3 and Secrets Manager through IRSA)"
helm upgrade --install payroll-suite charts/payroll-suite \
  --set image.py="$($TF output -raw ecr_py)" --set image.web="$($TF output -raw ecr_web)" \
  --set image.tag=cloud --set image.pullPolicy=Always \
  --set inCluster.postgres=false --set inCluster.s3=false \
  --set secretsManagerId="$($TF output -raw app_secret_id)" --set aws.bucket="$($TF output -raw bucket)" \
  --set serviceAccount.roleArn="$($TF output -raw app_role_arn)" \
  --set elasticsearch.heap=768m --set llm.threads=2 \
  --wait --timeout 20m | grep -E "STATUS|REVISION"
kubectl get pods -o wide | awk '{print $1, $2, $3, $4, $7}' | column -t

echo "== 6. wait for the ingress"
wait_http "$BASE_URL/api/pages?limit=1" 120

echo "== 7. headline, Playwright, Lighthouse against the cloud"
# cloud credentials for the demo user and the CMS admin come from Terraform (Secrets Manager), not .env
export OVERRIDE_DEMO_PASSWORD=$($TF output -raw demo_password) OVERRIDE_CMS_ADMIN_PASSWORD=$($TF output -raw cms_admin_password)
PAYROLL_API="$BASE_URL" PERIOD=2026-12 bash scripts/headline.sh 2>&1 | sed "s#$LB#<ingress>#g" | redact | tee "$OUT/logs/cloud-payroll-run.txt"
bash scripts/capture-proof.sh phase2
CHROME_PATH=$(cd tests/e2e && node -e "import('@playwright/test').then(m=>console.log(m.chromium.executablePath()))")
(cd tests/lighthouse && CHROME_PATH="$CHROME_PATH" LHCI_OUT="$OUT/tests/lighthouse" npx --prefix ../e2e lhci autorun --config=./lighthouserc.cjs) 2>&1 |
  sed "s#$LB#<ingress>#g" | tee "$OUT/tests/lighthouse.txt" || true
bash scripts/collect-cloud-proof.sh
echo "deploy complete. Run scripts/destroy.sh now."
