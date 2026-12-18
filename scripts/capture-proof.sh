#!/usr/bin/env bash
# Captures proof for a phase: `phase1` (local compose stack) or `phase2` (cloud, BASE_URL = ingress, run from deploy.sh).
# Logs are redacted (account ids, JWTs, IPs). Screenshots come from Playwright, never by hand.
set -euo pipefail
source "$(dirname "$0")/lib.sh"
cd "$ROOT"
ensure_env
PHASE="${1:?usage: capture-proof.sh phase1|phase2}"
case "$PHASE" in
  phase1) OUT="$ROOT/proof/phase1-local"; BASE_URL="${BASE_URL:-http://localhost:$WEB_PORT}" ;;
  phase2) OUT="$ROOT/proof/phase2-cloud"; : "${BASE_URL:?BASE_URL (ingress) required}" ;;
  *) echo "unknown phase $PHASE" >&2; exit 2 ;;
esac
export BASE_URL
mkdir -p "$OUT/logs" "$OUT/screenshots" "$OUT/tests"
L="$OUT/logs"
# docker exec into Linux containers: no Git Bash path conversion of the in-container paths
dx() { MSYS_NO_PATHCONV=1 $COMPOSE exec -T "$@"; }
CHROME_PATH=$(cd tests/e2e && node -e "import('@playwright/test').then(m=>console.log(m.chromium.executablePath()))")

if [ "$PHASE" = phase1 ]; then
  TOKEN=$(login_token)
  RUN_ID=$(cat "$LOCAL/last-run-id")

  echo "== payroll-run.txt"
  {
    echo "# Headline: POST /payroll/runs for 50 employees, end to end ($(date -u +%FT%TZ))"
    bash scripts/headline.sh
    RUN_ID=$(cat "$LOCAL/last-run-id")
    # two more reads of the finished run: the BFF serves them from Redis
    for _ in 1 2; do gql "$TOKEN" '{"query":"query($id:ID!){run(id:$id){status}}","variables":{"id":"'$RUN_ID'"}}' >/dev/null; done
    echo
    echo "# Service logs for run $RUN_ID (structured JSON)"
    $COMPOSE logs --no-log-prefix payroll invoicing search 2>/dev/null | grep "$RUN_ID" | grep -v '"llm categorised' | head -20
    echo
    echo "# LLM line categorisation for this run (first 6 of 20)"
    $COMPOSE logs --no-log-prefix invoicing 2>/dev/null | grep '"llm categorised' | tail -20 | head -6
    echo
    echo "# BFF Redis cache for the run summary"
    $COMPOSE logs --no-log-prefix bff 2>/dev/null | grep "$RUN_ID" | grep -E 'cache (hit|miss)' | tail -4
    echo
    echo "# Kafka: topic end offsets (one event per run, one per invoice)"
    dx kafka /opt/kafka/bin/kafka-get-offsets.sh --bootstrap-server localhost:9092 --topic payroll.run.completed
    dx kafka /opt/kafka/bin/kafka-get-offsets.sh --bootstrap-server localhost:9092 --topic invoice.issued
    echo "# Kafka: consumer groups"
    dx kafka /opt/kafka/bin/kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --all-groups 2>/dev/null | awk 'NF {print $1, $2, $3, $4, $5, $6}' | column -t
    echo
    echo "# PostgreSQL rows for the run"
    psql_q "select 'payslips', count(*) from payslips where run_id='$RUN_ID' union all select 'invoices', count(*) from invoices where run_id='$RUN_ID' union all select 'invoice_lines', count(*) from invoice_lines l join invoices i on i.id=l.invoice_id where i.run_id='$RUN_ID' union all select 'lines by llm', count(*) from invoice_lines l join invoices i on i.id=l.invoice_id where i.run_id='$RUN_ID' and l.source='llm'"
    echo
    echo "# S3 (LocalStack) payslip PDFs for the run"
    dx s3 awslocal s3 ls "s3://python-payroll-api-suite-payslips/payslips/2026-12/$RUN_ID/" | wc -l | xargs echo "objects:"
    echo
    echo "# Elasticsearch indexes"
    curl -fsS "localhost:59200/_cat/indices/invoices,employees?v&h=index,docs.count,store.size"
  } 2>&1 | redact >"$L/payroll-run.txt"

  echo "== grpc-call.txt"
  dx payroll python -m tools.grpc_call 2>&1 | redact >"$L/grpc-call.txt"

  echo "== graphql-query.txt"
  {
    Q='{"query":"query($id:ID!){ run(id:$id){ id period status payslips totals{currency grossMinor taxMinor netMinor employerMinor} invoices{costCentre totalMinor lines{text amountMinor category source}} } }","variables":{"id":"'$RUN_ID'"}}'
    echo "POST $BASE_URL/graphql  (Authorization: Bearer <jwt>)"
    echo "$Q" | python -m json.tool
    echo "--- response"
    gql "$TOKEN" "$Q" | python -c 'import json,sys; d=json.load(sys.stdin); d["data"]["run"]["invoices"]=d["data"]["run"]["invoices"][:2]; print(json.dumps(d, indent=2)); print("... (2 of 5 invoices shown)")'
    echo
    S='{"query":"{ searchInvoices(q:\"pension\"){ total hits{ costCentre categories score } categoryFacets{ key count } } }"}'
    echo "POST $BASE_URL/graphql"; echo "$S"
    echo "--- response"
    gql "$TOKEN" "$S" | python -m json.tool
  } 2>&1 | redact >"$L/graphql-query.txt"

  echo "== llm-categorise.txt"
  {
    echo "# POST /categorise on invoicing -> llama.cpp server (Qwen2.5-0.5B-Instruct Q4_K_M, OpenAI-compatible API)"
    curl -fsS "localhost:58080/v1/models" | python -c 'import json,sys; print("model:", json.load(sys.stdin)["data"][0]["id"])'
    for t in "Gross salaries, Finance team (10 employees)" "Pension scheme employer top-up" "Employer social security contributions, Sales" "Payroll bureau monthly charge" "Office plants for the Lisbon hub"; do
      curl -fsS -X POST "localhost:$INVOICING_PORT/categorise" -H "authorization: Bearer $TOKEN" -H 'content-type: application/json' -d "{\"text\": \"$t\"}"; echo
    done
    echo
    echo "# LLM down (container stopped): the 5 s timeout path falls back to keywords and says so"
    $COMPOSE stop llm >/dev/null 2>&1
    curl -fsS -X POST "localhost:$INVOICING_PORT/categorise" -H "authorization: Bearer $TOKEN" -H 'content-type: application/json' -d '{"text": "Private health insurance top-up, 10 members"}'; echo
    $COMPOSE logs --no-log-prefix invoicing 2>/dev/null | grep 'keyword fallback' | tail -1
    $COMPOSE start llm >/dev/null 2>&1
    wait_http "localhost:58080/health" 60 && echo "llm restarted"
  } 2>&1 | redact >"$L/llm-categorise.txt"

  echo "== ab-counts.txt"
  {
    echo "# CTA clicks per variant (middleware cookie cta_variant=A|B, click -> GraphQL ctaClick -> PostgreSQL)"
    for v in A B A B B; do
      curl -fsS -o /dev/null -b "cta_variant=$v" "$BASE_URL/"
      curl -fsS "$BASE_URL/graphql" -H 'content-type: application/json' -d "{\"query\":\"mutation{ctaClick(variant:\\\"$v\\\")}\"}"; echo "  <- variant $v"
    done
    echo "# variant shown for a new visitor (cookie set by middleware):"
    curl -fsS -D - -o /dev/null "$BASE_URL/" | grep -i 'set-cookie: cta_variant' | cut -d';' -f1
    echo "# SELECT variant, count(*) FROM cta_clicks GROUP BY variant"
    psql_q "select variant, count(*) from cta_clicks group by variant order by variant"
    echo "# GraphQL ctaCounts"
    curl -fsS "$BASE_URL/graphql" -H 'content-type: application/json' -d '{"query":"{ctaCounts{variant clicks}}"}'; echo
  } 2>&1 | redact >"$L/ab-counts.txt"

  echo "== auth-check.txt"
  {
    code() { curl -s -o /dev/null -w '%{http_code}' "$@"; }
    echo "GET  /payroll/runs without a token            -> $(code "localhost:$PAYROLL_PORT/payroll/runs")"
    echo "GET  /payroll/runs with a forged token        -> $(code "localhost:$PAYROLL_PORT/payroll/runs" -H 'authorization: Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJ4In0.forged')"
    echo "GET  /payroll/runs with the login JWT         -> $(code "localhost:$PAYROLL_PORT/payroll/runs" -H "authorization: Bearer $TOKEN")"
    echo "GET  /search?q=x without a token              -> $(code "localhost:$SEARCH_PORT/search?q=x")"
    echo "GraphQL run(id) without a token               -> $(curl -fsS "$BASE_URL/graphql" -H 'content-type: application/json' -d '{"query":"{run(id:\"x\"){id}}"}' | python -c 'import json,sys; print(json.load(sys.stdin)["errors"][0]["message"])')"
    echo "# login rate limit (Redis, 5 per minute per client IP), wrong password from one IP:"
    for i in 1 2 3 4 5 6 7; do
      echo "POST /auth/login attempt $i -> $(code -X POST "localhost:$BFF_PORT/auth/login" -H 'content-type: application/json' -H 'x-forwarded-for: 203.0.113.7' -d '{"username":"demo@payroll.local","password":"wrong"}')"
    done
    echo "# secrets: .env is gitignored and generated; on AWS they come from Secrets Manager (see phase2-cloud)"
    git check-ignore -v .env
  } 2>&1 | redact >"$L/auth-check.txt"
fi

echo "== screenshots ($PHASE)"
SB_PID=""
if [ "$PHASE" = phase1 ]; then
  [ -d web/storybook-static ] || pnpm --filter payroll-suite-web build-storybook
  # explicit .js type: Windows' registry can map .js to text/plain, and browsers then refuse the module scripts
  python -c "import functools, http.server as h, sys; h.SimpleHTTPRequestHandler.extensions_map.update({'.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.css': 'text/css'}); h.ThreadingHTTPServer(('127.0.0.1', 6106), functools.partial(h.SimpleHTTPRequestHandler, directory=sys.argv[1])).serve_forever()" \
    "$(cygpath -m "$ROOT/web/storybook-static" 2>/dev/null || echo "$ROOT/web/storybook-static")" >/dev/null 2>&1 &
  SB_PID=$!
  export STORYBOOK_URL=http://127.0.0.1:6106
  RUN_URL=$(gh run list --branch main --workflow ci --status success --limit 1 --json url --jq '.[0].url' 2>/dev/null || true)
  [ -n "$RUN_URL" ] && export CI_RUN_URL="$RUN_URL"
fi
SHOTS="$LOCAL/shots-$PHASE"
mkdir -p "$SHOTS"
(cd tests/e2e && PROOF_SCREENSHOTS="$SHOTS" PROOF_TESTS="$OUT/tests" DEMO_PASSWORD="$DEMO_PASSWORD" \
  CMS_ADMIN_PASSWORD="$CMS_ADMIN_PASSWORD" npx playwright test) || RC=$?
[ -n "$SB_PID" ] && kill "$SB_PID" 2>/dev/null || true
if [ "$PHASE" = phase1 ]; then
  cp "$SHOTS"/*.png "$OUT/screenshots/"
else
  cp "$SHOTS/03-run-page.png" "$OUT/screenshots/01-cloud-run-page.png"
  cp "$SHOTS/01-home.png" "$OUT/screenshots/02-cloud-home.png"
  for f in 02-pricing 03b-search 04-cms-before 04b-cms-editor 05-cms-after; do cp "$SHOTS/$f.png" "$OUT/screenshots/cloud-$f.png"; done
fi
ls "$OUT/screenshots"
exit "${RC:-0}"
