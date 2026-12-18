#!/usr/bin/env bash
# Demo data: country rates and 50 employees (idempotent), Kafka topics, the payslip bucket.
# The CMS seeds its admin user and pages itself on first start (payload onInit).
set -euo pipefail
source "$(dirname "$0")/lib.sh"
ensure_env
if [ -n "${KUBE_SEED:-}" ]; then
  kubectl exec deploy/payroll -- python -m common.seed
else
  $COMPOSE run --rm --no-deps migrate python -m common.seed
fi
