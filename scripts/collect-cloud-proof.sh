#!/usr/bin/env bash
# Phase 2 evidence from the CLI (no console login): deployed resources, S3 payslips, Secrets Manager, CloudWatch Logs.
set -uo pipefail
source "$(dirname "$0")/lib.sh"
cd "$ROOT"
export AWS_PROFILE=deployer AWS_REGION=ap-southeast-2 AWS_DEFAULT_REGION=ap-southeast-2 MSYS_NO_PATHCONV=1
export KUBECONFIG="$(cygpath -m "$LOCAL/kubeconfig-eks" 2>/dev/null || echo "$LOCAL/kubeconfig-eks")"
TF="terraform -chdir=infra"
OUT="$ROOT/proof/phase2-cloud"
LB=$(sed 's#http://##' "$LOCAL/cloud-base-url" 2>/dev/null || echo none)
NAME=python-payroll-api-suite
BUCKET=$($TF output -raw bucket)
LOG_GROUP=$($TF output -raw log_group)
scrub() { redact | sed -e "s#$LB#<ingress>#g" -e "s#$($TF output -raw db_endpoint)#<rds-endpoint>#g"; }
{
  echo "# Deployed resources ($(date -u +%FT%TZ)), from Terraform state and describe calls"
  echo; echo "## terraform state list"; $TF state list
  echo; echo "## EKS"; aws eks describe-cluster --name $NAME --query 'cluster.{name:name,version:version,status:status,platform:platformVersion}' --output table
  aws eks describe-nodegroup --cluster-name $NAME --nodegroup-name main --query 'nodegroup.{instanceTypes:instanceTypes,desired:scalingConfig.desiredSize,status:status}' --output table
  echo; echo "## RDS"; aws rds describe-db-instances --db-instance-identifier $NAME --query 'DBInstances[0].{class:DBInstanceClass,engine:Engine,version:EngineVersion,multiAZ:MultiAZ,public:PubliclyAccessible,status:DBInstanceStatus}' --output table
  echo; echo "## S3 payslip PDFs (bucket $BUCKET)"
  aws s3 ls "s3://$BUCKET/payslips/" --recursive --summarize | tail -2
  aws s3 ls "s3://$BUCKET/payslips/" --recursive | head -3
  echo; echo "## ECR"
  for r in py web; do aws ecr describe-images --repository-name $NAME/$r --query 'imageDetails[].{repo:repositoryName,tag:imageTags[0],sizeMB:imageSizeInBytes}' --output table; done
  echo; echo "## Secrets Manager (value never printed)"; aws secretsmanager describe-secret --secret-id "$($TF output -raw app_secret_id)" --query '{name:Name,lastAccessed:LastAccessedDate}' --output table
  echo; echo "## IAM roles for service accounts"; kubectl get sa payroll-suite -o jsonpath='{.metadata.annotations}'; echo; kubectl -n amazon-cloudwatch get sa fluent-bit -o jsonpath='{.metadata.annotations}'; echo
  echo; echo "## Load balancer"; aws elb describe-load-balancers --query 'LoadBalancerDescriptions[].{dns:DNSName,instances:length(Instances)}' --output table
  echo; echo "## Kubernetes"; kubectl get nodes -o wide | awk '{print $1,$2,$5,$6}'; kubectl get pods -A -o wide | awk '{print $1,$2,$3,$4,$8}' | column -t
  kubectl get ingress payroll-suite
  echo; echo "## helm"; helm list -A
} 2>&1 | scrub >"$OUT/resources.txt"
{
  echo "# CloudWatch Logs sample: $LOG_GROUP ($(date -u +%FT%TZ))"
  echo "## log streams"
  aws logs describe-log-streams --log-group-name "$LOG_GROUP" --order-by LastEventTime --descending --max-items 15 --query 'logStreams[].logStreamName' --output text | tr '\t' '\n' | sed -E 's/_[0-9a-f]{64}\.log$//'
  for pattern in '"payroll run completed"' '"invoice issued over gRPC"' '"llm categorised line"' '"invoice indexed"'; do
    echo; echo "## filter $pattern"
    aws logs filter-log-events --log-group-name "$LOG_GROUP" --filter-pattern "$pattern" --max-items 3 --query 'events[].message' --output text | tr '\t' '\n' | cut -c1-500
  done
} 2>&1 | scrub >"$OUT/logs/cloudwatch-sample.txt"
{
  echo "# kubectl: secrets init container (Secrets Manager via IRSA) and service logs"
  kubectl logs deploy/web -c cms-db 2>&1
  kubectl logs job/migrate 2>&1 | tail -3
  kubectl logs deploy/invoicing --tail=8 2>&1 | cut -c1-400
} 2>&1 | scrub >"$OUT/logs/pods.txt"
echo "collected: resources.txt, logs/cloudwatch-sample.txt, logs/pods.txt"
