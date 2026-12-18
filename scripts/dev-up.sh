#!/usr/bin/env bash
# Start the whole local stack (compose project `ppas`), wait until the web app answers, then seed.
set -euo pipefail
source "$(dirname "$0")/lib.sh"
ensure_env
$COMPOSE up -d --build "$@"
wait_http "http://localhost:${WEB_PORT}/api/pages?limit=1" 150
bash "$ROOT/scripts/seed.sh"
echo "web: http://localhost:${WEB_PORT}   admin: http://localhost:${WEB_PORT}/admin   graphql: http://localhost:${BFF_PORT}/graphql"
