#!/usr/bin/env bash
# Phase 1: run the Helm chart once on kind (NGINX ingress, every pod in-cluster) and the headline through the ingress.
# Prints the log for proof/phase1-local/logs/helm-status.txt. Deletes the cluster at the end unless KEEP_KIND=1.
set -uo pipefail
source "$(dirname "$0")/lib.sh"
cd "$ROOT"
ensure_env
CLUSTER=ppas
KCFG=$(cygpath -m "$LOCAL/kubeconfig-kind" 2>/dev/null || echo "$LOCAL/kubeconfig-kind")
export KUBECONFIG="$KCFG"
INGRESS_PORT=18590

cat >"$LOCAL/kind.yaml" <<YAML
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
nodes:
  - role: control-plane
    labels: { ingress-ready: "true" }
    extraPortMappings:
      - { containerPort: 80, hostPort: $INGRESS_PORT, listenAddress: "127.0.0.1" }
YAML
echo "== kind cluster $CLUSTER"
kind get clusters 2>/dev/null | grep -qx "$CLUSTER" || kind create cluster --name "$CLUSTER" --config "$(cygpath -m "$LOCAL/kind.yaml")" --kubeconfig "$KCFG" --wait 120s
# images come from the host's Docker (docker save | ctr import), nothing is pulled inside kind
CTRL_IMG=registry.k8s.io/ingress-nginx/controller:v1.15.1
for img in python-payroll-api-suite/py:dev python-payroll-api-suite/web:dev postgres:16.11 apache/kafka:3.9.1 \
  docker.elastic.co/elasticsearch/elasticsearch:8.19.26 redis:7.4.12-alpine localstack/localstack:4.9.2 \
  ghcr.io/ggml-org/llama.cpp:server-v1.2.0 "$CTRL_IMG"; do
  docker image inspect "$img" >/dev/null 2>&1 || docker pull -q "$img" >/dev/null
  docker exec "$CLUSTER-control-plane" crictl inspecti "$img" >/dev/null 2>&1 && continue
  docker save --platform linux/amd64 "$img" | docker exec -i "$CLUSTER-control-plane" ctr -n k8s.io images import --digests - >/dev/null
  echo "loaded $img"
done

echo "== NGINX ingress controller (ingress-nginx chart 4.15.1)"
helm repo add ingress-nginx https://kubernetes.github.io/ingress-nginx >/dev/null 2>&1
helm repo update ingress-nginx >/dev/null 2>&1
helm upgrade --install ingress-nginx ingress-nginx/ingress-nginx --version 4.15.1 -n ingress-nginx --create-namespace \
  --set controller.hostPort.enabled=true --set controller.service.type=ClusterIP \
  --set-string controller.nodeSelector.ingress-ready=true --set controller.image.digest= --set controller.image.pullPolicy=IfNotPresent \
  --set controller.admissionWebhooks.enabled=false --wait --timeout 5m | grep -E "STATUS|REVISION"

echo "== helm upgrade --install payroll-suite (kind values: in-cluster PostgreSQL and S3)"
helm upgrade --install payroll-suite charts/payroll-suite \
  --set secrets.postgresPassword="$POSTGRES_PASSWORD" --set secrets.jwtSecret="$JWT_SECRET" \
  --set secrets.payloadSecret="$PAYLOAD_SECRET" --set secrets.demoPassword="$DEMO_PASSWORD" \
  --set secrets.cmsAdminPassword="$CMS_ADMIN_PASSWORD" --wait --timeout 15m | grep -E "STATUS|REVISION"
helm status payroll-suite | grep -E "NAME|STATUS|REVISION|DEPLOYED"
kubectl get pods -o wide | awk '{print $1, $2, $3, $5}' | column -t
kubectl get ingress payroll-suite

echo "== headline through the ingress (http://localhost:$INGRESS_PORT)"
wait_http "http://localhost:$INGRESS_PORT/api/pages?limit=1" 120
BASE_URL="http://localhost:$INGRESS_PORT" PAYROLL_API="http://localhost:$INGRESS_PORT" PERIOD=2026-11 \
  bash scripts/headline.sh 2>&1 | grep -E "^==|status=|total=|HEADLINE"
RC=${PIPESTATUS[0]}

if [ "${KEEP_KIND:-}" != 1 ]; then
  echo "== delete the kind cluster"
  kind delete cluster --name "$CLUSTER" --kubeconfig "$KCFG"
fi
exit "$RC"
