# Proof index

Each line: the artifact and what it proves. Logs are redacted (account ids, JWTs, IPs, the ingress host).

## Phase 1: local (Docker Compose, kind)

### Tests (`phase1-local/tests/`)

- `pytest-unit.xml`: run calculator (written first: rounding half up in minor units, per-cost-centre sums) and the LLM keyword fallback.
- `pytest-contract.xml`: GraphQL schema snapshot, the four OpenAPI documents validate, gRPC stubs match `invoicing.proto`.
- `pytest-integration.xml`: Testcontainers with PostgreSQL (a 50-employee run), Kafka (event round trip), Elasticsearch (text query, category filter and facet), Redis (rate limit, cache).
- `vitest.xml`: CategoryBadge and InvoiceTable components.
- `headline.txt`: the timed headline run (50 payslips -> 5 invoices -> 20 categorised lines -> searchable).
- `playwright.xml`, `playwright-report/`: payroll run to search, marketing A/B with a counted click, CMS publish changes the live page.
- `lighthouse/`: Lighthouse CI reports for `/` and `/pricing` (performance, accessibility, SEO at least 0.9).

### Logs (`phase1-local/logs/`)

- `payroll-run.txt`: the headline plus each service's JSON logs for the run, LLM categorisations, BFF Redis cache hit/miss, Kafka topic offsets and consumer groups, PostgreSQL row counts, S3 PDFs, Elasticsearch index counts.
- `grpc-call.txt`: one `InvoicingService/IssueInvoice` call, request and response with categories and sources.
- `graphql-query.txt`: `run(id)` with totals and categorised lines, and `searchInvoices` with scores and the category facet.
- `llm-categorise.txt`: llama.cpp model id, five lines categorised by the LLM, then the LLM container stopped and the keyword fallback marked `fallback`.
- `ab-counts.txt`: CTA clicks per variant in PostgreSQL and through GraphQL; the middleware cookie for a new visitor.
- `auth-check.txt`: 401 without or with a forged token, 200 with the login JWT, login rate limit 401 x5 then 429.
- `openapi.json`: the OpenAPI documents of payroll, invoicing, search and bff.
- `helm-status.txt`: the chart on kind (every pod in-cluster) and the headline through the NGINX ingress.

### Screenshots (`phase1-local/screenshots/`)

- `01-home.png`: home page from Payload CMS blocks with the CTA variant for this visitor.
- `02-pricing.png`: pricing page from the CMS.
- `03-run-page.png`: run page: 50 payslips, totals, 5 invoices, every line with category and source.
- `03b-search.png`: invoice search with highlights and the category facet.
- `04-cms-before.png`, `04b-cms-editor.png`, `05-cms-after.png`: live price before, the edit in Payload admin, live price after publishing.
- `06-storybook.png`: Storybook with the InvoiceTable story.
- `07-ci.png`: GitHub Actions run on `main`, all jobs green.
