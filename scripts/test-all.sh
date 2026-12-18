#!/usr/bin/env bash
# Every local test layer; exits non-zero on the first failing layer. Reports go to proof/<phase>/tests.
# Layers: ruff, pytest unit, contract (GraphQL snapshot, OpenAPI, gRPC stubs), buf lint, Testcontainers,
# tsc, Vitest, Storybook build, headline run, Playwright, Lighthouse CI.
set -euo pipefail
source "$(dirname "$0")/lib.sh"
cd "$ROOT"
ensure_env
OUT="$ROOT/proof/${PROOF_PHASE:-phase1-local}"
T="$OUT/tests"
mkdir -p "$T" "$OUT/logs"
step() { printf '\n==== %s\n' "$1"; }

step "1/11 ruff (lint + format)"
(cd services && uv run ruff check . && uv run ruff format --check .)
step "2/11 pytest unit (run calculator written first, LLM fallback)"
(cd services && uv run pytest tests/unit -q -p no:warnings --junitxml="$T/pytest-unit.xml")
step "3/11 contract: GraphQL schema snapshot, OpenAPI validation, gRPC stubs vs proto"
(cd services && CONTRACT_OUT="$OUT/logs/openapi.json" uv run pytest tests/contract -q -p no:warnings --junitxml="$T/pytest-contract.xml")
step "4/11 buf lint"
(cd proto && buf lint && echo "buf lint: OK")
step "5/11 Testcontainers: PostgreSQL, Kafka, Elasticsearch, Redis"
(cd services && uv run pytest tests/integration -q -p no:warnings --junitxml="$T/pytest-integration.xml")
step "6/11 web: tsc"
pnpm --filter payroll-suite-web lint
step "7/11 Vitest (CategoryBadge, InvoiceTable)"
VITEST_JUNIT="$T/vitest.xml" pnpm --filter payroll-suite-web test
step "8/11 Storybook build"
pnpm --filter payroll-suite-web build-storybook
step "9/11 headline payroll run (stack via scripts/dev-up.sh)"
curl -fsS -o /dev/null "http://localhost:$WEB_PORT/api/pages?limit=1" 2>/dev/null || bash scripts/dev-up.sh
bash scripts/headline.sh | tee "$T/headline.txt"
step "10/11 Playwright: payroll run to search, marketing A/B, CMS publish"
(cd tests/e2e && PROOF_TESTS="$T" npx playwright test)
step "11/11 Lighthouse CI: SEO, performance, accessibility >= 0.9"
CHROME_PATH=$(cd tests/e2e && node -e "import('@playwright/test').then(m=>console.log(m.chromium.executablePath()))")
(cd tests/lighthouse && CHROME_PATH="$CHROME_PATH" LHCI_OUT="$T/lighthouse" npx --prefix ../e2e lhci autorun --config=./lighthouserc.cjs)
printf '\nALL LAYERS GREEN\n'
