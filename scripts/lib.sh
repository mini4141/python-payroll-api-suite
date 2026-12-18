#!/usr/bin/env bash
# Shared helpers. Source this, do not execute it.
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOCAL="$ROOT/.local"
mkdir -p "$LOCAL"
ROOT_W=$(cygpath -m "$ROOT" 2>/dev/null || echo "$ROOT")
COMPOSE="docker compose -f $ROOT_W/docker-compose.yml --env-file $ROOT_W/.env"

rand() { head -c 32 /dev/urandom | od -An -tx1 | tr -d ' \n' | head -c "${1:-24}"; }

# .env from .env.example, every empty secret filled with a random value (once).
ensure_env() {
  [ -f "$ROOT/.env" ] || cp "$ROOT/.env.example" "$ROOT/.env"
  local key
  for key in POSTGRES_PASSWORD JWT_SECRET PAYLOAD_SECRET DEMO_PASSWORD CMS_ADMIN_PASSWORD; do
    if grep -q "^$key=$" "$ROOT/.env"; then sed -i "s/^$key=$/$key=$(rand)/" "$ROOT/.env"; fi
  done
  set -a
  # shellcheck disable=SC1091
  . "$ROOT/.env"
  set +a
  # cloud runs use the demo and CMS admin passwords from Secrets Manager (Terraform), not the local .env
  [ -n "${OVERRIDE_DEMO_PASSWORD:-}" ] && DEMO_PASSWORD=$OVERRIDE_DEMO_PASSWORD
  [ -n "${OVERRIDE_CMS_ADMIN_PASSWORD:-}" ] && CMS_ADMIN_PASSWORD=$OVERRIDE_CMS_ADMIN_PASSWORD
  return 0
}

wait_http() { # url tries
  local i
  for ((i = 0; i < ${2:-90}; i++)); do
    curl -fsS -o /dev/null "$1" 2>/dev/null && return 0
    sleep 2
  done
  echo "timed out waiting for $1" >&2
  return 1
}

# BASE_URL: the web app (it proxies /graphql to the BFF). Local: http://localhost:3000, cloud: the ingress.
login_token() {
  curl -fsS "$BASE_URL/graphql" -H 'content-type: application/json' \
    -d "{\"query\":\"mutation{login(username:\\\"demo@payroll.local\\\",password:\\\"$DEMO_PASSWORD\\\"){token}}\"}" |
    sed -E 's/.*"token":"([^"]+)".*/\1/'
}

gql() { # token query-json
  curl -fsS "$BASE_URL/graphql" -H 'content-type: application/json' -H "authorization: Bearer $1" -d "$2"
}

psql_q() { # sql (local Postgres container, or PSQL override in the cloud)
  MSYS_NO_PATHCONV=1 ${PSQL:-$COMPOSE exec -T postgres psql -U payroll -d payroll} -At -c "$1"
}

redact() { sed -E -e 's/[0-9]{12}/<account>/g' -e 's/(eyJ[A-Za-z0-9_-]{10})[A-Za-z0-9._-]+/\1<redacted-jwt>/g' -e 's/([0-9]{1,3}\.){3}[0-9]{1,3}/<ip>/g'; }
