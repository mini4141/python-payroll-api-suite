#!/usr/bin/env bash
# Headline: POST /payroll/runs for 50 seeded employees -> payslips + PDFs -> Kafka payroll.run.completed
# -> invoicing over gRPC -> LLM categories -> Kafka invoice.issued -> Elasticsearch -> GraphQL. Timed.
# BASE_URL: the web app (GraphQL proxy). PAYROLL_API: the payroll REST API (local port, or the ingress in the cloud).
set -euo pipefail
source "$(dirname "$0")/lib.sh"
ensure_env
BASE_URL="${BASE_URL:-http://localhost:$WEB_PORT}"
PAYROLL_API="${PAYROLL_API:-http://localhost:$PAYROLL_PORT}"
PERIOD="${PERIOD:-2026-12}"
TOKEN=$(login_token)
[ -n "$TOKEN" ] || { echo "login failed" >&2; exit 1; }

echo "== POST $PAYROLL_API/payroll/runs {\"period\": \"$PERIOD\"}"
start=$(date +%s.%N)
RUN=$(curl -fsS -X POST "$PAYROLL_API/payroll/runs" -H "authorization: Bearer $TOKEN" -H 'content-type: application/json' \
  -d "{\"period\": \"$PERIOD\"}")
echo "$RUN" | python -m json.tool
RUN_ID=$(echo "$RUN" | python -c 'import json,sys; print(json.load(sys.stdin)["id"])')

echo "== poll GraphQL run(id) until every cost centre is invoiced"
Q='{"query":"query($id:ID!){run(id:$id){status payslips totals{grossMinor netMinor} invoices{costCentre totalMinor lines{category source}}}}","variables":{"id":"'$RUN_ID'"}}'
for _ in $(seq 1 120); do
  DOC=$(gql "$TOKEN" "$Q")
  STATUS=$(echo "$DOC" | python -c 'import json,sys; print(json.load(sys.stdin)["data"]["run"]["status"])')
  [ "$STATUS" = invoiced ] && break
  sleep 1
done
DOC="$DOC" python - <<'PY'
import json, os
run = json.loads(os.environ["DOC"])["data"]["run"]
lines = [l for i in run["invoices"] for l in i["lines"]]
src = {s: sum(1 for l in lines if l["source"] == s) for s in ("llm", "fallback")}
cats = sorted({l["category"] for l in lines})
print(f"status={run['status']} payslips={run['payslips']} invoices={len(run['invoices'])} lines={len(lines)} sources={src} categories={cats}")
print(f"gross={run['totals']['grossMinor']} net={run['totals']['netMinor']} (EUR minor units)")
assert run["status"] == "invoiced" and run["payslips"] == 50 and len(run["invoices"]) == 5
assert all(l["category"] and l["source"] in ("llm", "fallback") for l in lines)
PY

echo "== search: \"health insurance Engineering\" (GraphQL -> search -> Elasticsearch)"
for _ in $(seq 1 60); do
  S=$(gql "$TOKEN" '{"query":"query($r:String){searchInvoices(q:\"health insurance Engineering\", runId:$r){total hits{costCentre categories} categoryFacets{key count}}}","variables":{"r":"'$RUN_ID'"}}')
  echo "$S" | grep -q '"total":5' && break
  sleep 1
done
end=$(date +%s.%N)
S="$S" python - <<'PY'
import json, os
r = json.loads(os.environ["S"])["data"]["searchInvoices"]
assert r["total"] == 5, f"only {r['total']} of 5 invoices indexed after 60 s"
print(f"total={r['total']} first={r['hits'][0]['costCentre']} facets={[(f['key'], f['count']) for f in r['categoryFacets']]}")
assert r["hits"][0]["costCentre"] == "Engineering"
PY
ELAPSED=$(python -c "print(f'{$end - $start:.1f}')")
echo "run_id=$RUN_ID"
python -c "import sys; sys.exit(0 if $ELAPSED < 60 else 1)" || { echo "HEADLINE FAIL: took $ELAPSED s (limit 60 s)"; exit 1; }
echo "HEADLINE PASS: 50 payslips -> 5 invoices -> indexed and searchable in $ELAPSED s (limit 60 s)"
echo "$RUN_ID" >"$LOCAL/last-run-id"
