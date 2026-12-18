# SPECS.md: Python Payroll API Suite

## 1. Summary

A payroll and invoicing product for companies that employ people in several countries. **payroll** (FastAPI) runs a monthly payroll and emits a Kafka event; **invoicing** (FastAPI) receives line items over gRPC, issues invoices and asks a local LLM to categorise each line; **search** (FastAPI) indexes employees and invoices in Elasticsearch. A Strawberry **GraphQL BFF** serves a Next.js app. The same Next.js app renders the product's marketing pages from Payload CMS, with one A/B test on the call to action.

Flow: `POST /payroll/runs` -> payslips in PostgreSQL and S3 -> Kafka `payroll.run.completed` -> invoicing over gRPC -> LLM categorisation -> Kafka `invoice.issued` -> search index -> GraphQL -> Next.js.

**Demo story:**
1. Open the marketing home page (from the CMS), click the CTA (variant A or B).
2. Log in to the app and start a payroll run for 50 employees.
3. Watch the run page fill: payslips, invoices, categorised lines.
4. Search invoices by text and category.
5. Edit the pricing block in Payload CMS, publish, reload the page.
6. Repeat 2 to 4 on EKS.

## 2. Requirement coverage matrix

Each row is a requirement found in the mapped jobs, in generic words (no company names). `Covered by` points to code or config. `Proof` points to a file in `proof/`.

| Requirement | Covered by | Proof |
|---|---|---|
| Python with FastAPI | `services/*` | `tests/pytest-*.xml` |
| Microservices design | three services, BFF | `docs/architecture.md` |
| REST, gRPC, GraphQL, OpenAPI | routers, `proto/`, `bff/` | `logs/openapi.json`, `logs/grpc-call.txt`, `logs/graphql-query.txt` |
| SQL and NoSQL stores, Redis, Kafka, Elasticsearch | PostgreSQL, Elasticsearch, Redis, Kafka | `logs/payroll-run.txt` |
| AI-assisted development with review | `docs/AI_USAGE.md` | `docs/AI_USAGE.md` |
| Payroll, payments, invoicing domain | payroll and invoicing services | `screenshots/03-run-page.png` |
| TDD and tests as the safety net | pytest first for the run calculator | `tests/` |
| React and TypeScript front end | `web/` | `screenshots/03-run-page.png` |
| Java/Spring or Python back end, REST and GraphQL APIs | FastAPI plus Strawberry | `logs/graphql-query.txt` |
| AWS | `infra/` | `phase2-cloud/resources.txt` |
| Storybook and design collaboration | `web/.storybook` | `screenshots/06-storybook.png` |
| Python, SQL, React and Next.js in production services | services, Next.js app | `screenshots/03-run-page.png` |
| Secure systems: auth, API security, secrets | JWT auth in BFF, Secrets Manager | `logs/auth-check.txt` |
| Docker and Kubernetes | images, Helm chart | `logs/helm-status.txt` |
| LLM inference engine (vLLM class) | llama.cpp server | `logs/llm-categorise.txt` |
| Website with React, TypeScript, Tailwind | `web/app/(marketing)` | `screenshots/01-home.png` |
| CMS and publishing workflow | Payload CMS | `screenshots/04-cms-before.png`, `05-cms-after.png` |
| SEO, performance, accessibility | Lighthouse CI budgets | `tests/lighthouse/` |
| A/B experiments | middleware variant cookie, click counts | `logs/ab-counts.txt` |

Mapped jobs (internal, kept out of the repo): 15, 19, 21, 26. Headline items: FastAPI, gRPC, GraphQL, Kafka, Elasticsearch, Next.js, Tailwind, CMS, LLM inference.

## 3. Architecture

```mermaid
flowchart LR
  B[Browser] --> W[Next.js app and marketing site]
  W --> CMS[Payload CMS]
  W -->|GraphQL| BFF[Strawberry BFF]
  BFF --> PY[payroll]
  BFF --> SE[search]
  PY -->|gRPC| IN[invoicing]
  PY -->|Kafka| K[(Kafka)]
  IN -->|Kafka| K
  K --> SE
  IN --> LLM[llama.cpp server]
  SE --> ES[(Elasticsearch)]
  PY & IN & CMS --> PG[(PostgreSQL)]
  PY --> S3[(S3 payslips)]
  BFF --> R[(Redis)]
```

## 4. Repository layout

```
services/payroll  invoicing  search  bff
proto/            invoicing.proto (buf)
web/              Next.js app, (marketing) routes, components, .storybook, payload config
charts/  infra/  scripts/  tests/e2e  tests/lighthouse  docs/  proof/
```

## 5. Features (end-to-end)

### F1: Payroll run
- `POST /payroll/runs {period}` computes gross, flat tax and net per employee, stores payslips, writes PDFs to S3 (MinIO locally), emits `payroll.run.completed`.
- **Accept:** 50 payslips and one event for a run.

### F2: Invoicing over gRPC with LLM categories
- `Invoicing.IssueInvoice` creates invoices per cost centre; each line is categorised by the LLM (timeout and keyword fallback).
- **Accept:** every line has a category and a `source` field.

### F3: Search
- Consumes `invoice.issued`, indexes invoices and employees; `GET /search?q=&category=` with a facet.
- **Accept:** a text query returns the expected invoice first.

### F4: GraphQL BFF and Next.js app
- `run(id)`, `searchInvoices(q)` queries, JWT auth, Redis cache for run summaries; the run page and search page use Tailwind components from Storybook.
- **Accept:** the run page shows totals and search results.

### F5: Marketing site and CMS
- Home and pricing pages built from Payload blocks; publish triggers revalidation; CTA variant A or B by cookie; clicks stored.
- **Accept:** the page changes after publish; both variants have counts.

## 6. Data model

- `employees(id, name, country, cost_centre, salary_minor, currency)`, `payroll_runs(id, period, status)`
- `payslips(id, run_id, employee_id, gross_minor, tax_minor, net_minor, pdf_key)`
- `invoices(id, run_id, cost_centre, total_minor)`, `invoice_lines(id, invoice_id, text, amount_minor, category, source)`
- `cta_clicks(variant, ts)`; Payload tables for pages and media

## 7. Interfaces

- **REST (OpenAPI):** `POST /payroll/runs`, `GET /payroll/runs/{id}`, `GET /search`
- **gRPC:** `Invoicing.IssueInvoice`
- **GraphQL:** `run(id)`, `searchInvoices(q, category)`
- **Kafka:** `payroll.run.completed`, `invoice.issued`

## 8. Test plan

| Layer | Test |
|---|---|
| Unit | pytest: run calculator (written first), category fallback |
| Integration | Testcontainers: PostgreSQL, Kafka, Elasticsearch, Redis |
| Contract | `buf lint`, GraphQL schema snapshot, OpenAPI lint |
| Front end | Vitest for two components, Storybook build |
| End-to-end | Playwright: payroll run to search; CMS publish |
| Web quality | Lighthouse CI: SEO, performance, accessibility at least 90 |

## 9. Phase 1: Local

Docker Compose runs PostgreSQL, Kafka, Elasticsearch, Redis, MinIO, llama.cpp, the services, the BFF and Next.js with Payload; kind runs the Helm chart once.

- [ ] `tests/`: pytest, Vitest, Playwright, Lighthouse reports
- [ ] `logs/`: payroll-run, grpc-call, graphql-query, llm-categorise, ab-counts, auth-check, openapi.json
- [ ] `screenshots/01-home.png`, `02-pricing.png`, `03-run-page.png`, `04-cms-before.png`, `05-cms-after.png`, `06-storybook.png`, `07-ci.png`

## 10. Phase 2: Cloud (AWS)

| Local | AWS |
|---|---|
| PostgreSQL container | RDS PostgreSQL |
| MinIO | S3 |
| kind | EKS |
| `.env` secrets | Secrets Manager (External Secrets or init script) |
| local registry | ECR |

`scripts/deploy.sh`:
1. `terraform apply` creates VPC (public subnets), EKS, ECR, RDS, S3 and secrets.
2. Build, push and `helm upgrade --install` (Kafka, Elasticsearch, Redis, llama.cpp as pods).
3. Run Alembic and Payload migrations, seed employees and pages.
4. Run the Playwright payroll test and Lighthouse against the ingress URL.

- [ ] `screenshots/01-cloud-run-page.png`, `02-cloud-home.png`
- [ ] `logs/cloud-payroll-run.txt`, `resources.txt`

## 11. Phase 3: Destroy

`destroy.sh` uninstalls releases, waits for the load balancer to go, empties ECR and S3, then `terraform destroy`. `verify-destroyed.sh` checks for no EKS cluster, RDS instance, S3 bucket, ECR repo, load balancer or EBS volume tagged for the project.

## 12. Out of scope

No real tax rules, no bank payouts, no multi-tenant billing, no GPU inference.
