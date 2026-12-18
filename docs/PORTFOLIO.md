# Python Payroll API Suite

**A payroll and invoicing product for teams in several countries: FastAPI microservices over REST, gRPC and Kafka, a local LLM that categorises invoice lines, Elasticsearch search, a Strawberry GraphQL BFF and a Next.js app with Payload CMS marketing pages, on EKS.**

Repository: https://github.com/mini4141/python-payroll-api-suite

## The problem

Global payroll is many systems that must agree on money: payslips per country, invoices per cost centre, and a finance team that needs to find any line later. Each step has a different shape (a calculation, a typed service call, a fact other services react to, a free-text search), and the product also needs a public website that marketing can change without a deploy.

The one provable behaviour: **a payroll run for 50 employees ends as categorised, searchable invoices on screen within a minute.** Measured: 9 to 14 s locally (Docker Compose and kind), 15.8 s on EKS (the browser run page showed "invoiced" after 7.6 s).

## Architecture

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
  PY & IN & CMS --> PG[(PostgreSQL / RDS)]
  PY --> S3[(S3 payslips)]
  BFF --> R[(Redis)]
```

1. `POST /payroll/runs` computes gross, flat tax and net in integer minor units for 50 employees, stores payslips, writes 50 PDFs to S3 and emits `payroll.run.completed`.
2. Payroll's own consumer reads that event and calls `InvoicingService.IssueInvoice` over gRPC once per cost centre (5 invoices, 20 lines).
3. Invoicing asks a local llama.cpp model (Qwen2.5-0.5B, JSON-schema constrained to five categories) to tag each line, with a 5 s timeout and a keyword fallback; the line stores `source = llm | fallback`. It emits `invoice.issued`.
4. Search consumes both topics into Elasticsearch (`invoices`, `employees`), with text search, a category filter and a facet.
5. The BFF serves `run(id)` and `searchInvoices` to the Next.js run and search pages; Redis caches finished runs and rate-limits logins.
6. The same Next.js app renders home and pricing from Payload CMS blocks; publishing in the admin revalidates the live page. Middleware assigns CTA variant A or B by cookie; clicks are counted in PostgreSQL.

## Stack -> requirement

| Requirement in the target roles | Where it is shown |
|---|---|
| Python, FastAPI microservices | `services/payroll`, `invoicing`, `search`, `bff`; pytest reports |
| REST + OpenAPI, gRPC, GraphQL | OpenAPI validated in tests; `proto/` linted with buf; Strawberry schema snapshot; `logs/grpc-call.txt`, `logs/graphql-query.txt` |
| SQL and NoSQL, Redis, Kafka, Elasticsearch | `logs/payroll-run.txt` (row counts, topic offsets, consumer lag 0, index counts, cache hits) |
| LLM inference engine | llama.cpp server behind an OpenAI-compatible API; `logs/llm-categorise.txt` incl. the fallback path |
| TDD and tests as a safety net | run calculator test written first; 11 test layers in `scripts/test-all.sh`, all in CI |
| React, TypeScript, Next.js, Tailwind, Storybook | `web/`; `screenshots/03-run-page.png`, `06-storybook.png` |
| CMS workflow, SEO, performance, accessibility, A/B tests | Payload publish before/after screenshots; Lighthouse at least 0.9; `logs/ab-counts.txt` |
| Secure systems | JWT on every API, Redis login rate limit, Secrets Manager through IRSA; `logs/auth-check.txt` |
| Docker, Kubernetes, AWS | one Helm chart on kind and EKS; Terraform for VPC, EKS, RDS, S3, ECR, Secrets Manager, CloudWatch |
| AI-assisted development | `docs/AI_USAGE.md`, with three generated bugs the tests caught |

## Screenshots

| | |
|---|---|
| Run page: 50 payslips, totals, 5 invoices, every line with category and source | ![run](../proof/phase1-local/screenshots/03-run-page.png) |
| Search with highlights and the category facet | ![search](../proof/phase1-local/screenshots/03b-search.png) |
| Home page from CMS blocks, CTA variant B | ![home](../proof/phase1-local/screenshots/01-home.png) |
| Editing the pricing block in Payload | ![cms](../proof/phase1-local/screenshots/04b-cms-editor.png) |
| Pricing before and after publishing | ![before](../proof/phase1-local/screenshots/04-cms-before.png) ![after](../proof/phase1-local/screenshots/05-cms-after.png) |
| Storybook | ![storybook](../proof/phase1-local/screenshots/06-storybook.png) |
| CI on `main` | ![ci](../proof/phase1-local/screenshots/07-ci.png) |
| Run page on EKS | ![cloud run](../proof/phase2-cloud/screenshots/01-cloud-run-page.png) |
| Home page on EKS | ![cloud home](../proof/phase2-cloud/screenshots/02-cloud-home.png) |

## What was hard

- **CMS publish that really changes the page.** Payload's hook called `revalidatePath` for each concrete URL and the on-demand ISR page stayed cached. The Playwright test that edits a price in the admin and reloads `/pricing` caught it; page data is now cached under a `pages` tag that the publish hook revalidates.
- **A/B without losing static pages.** Reading the cookie in the page would make it dynamic. Middleware assigns the variant and rewrites `/` to `/a` or `/b`, so both variants stay cached HTML, and Lighthouse stays at 0.9+.
- **A small model on a CPU.** 20 lines per run through a 0.5B model must finish well inside a minute. JSON-schema constrained output (only five valid answers), four parallel slots and a 5 s timeout with a recorded keyword fallback keep the run fast and honest: the UI shows which lines the model decided. The 0.5B model is right on the product's own lines and wrong on unfamiliar ones ("Pension scheme employer top-up" came back as fees), which the proof log shows as it is.
- **kind under load.** Loading 9 images (Elasticsearch alone is 1.3 GB) into kind made the control plane lose leader election; it recovers, and the headline waits for indexing instead of a fixed sleep.
- **RDS enforces TLS.** PostgreSQL 16 on RDS refuses plain connections. asyncpg negotiates TLS on its own, node-postgres (Payload) does not, so the CMS pod failed on first deploy; the CMS connection string in Secrets Manager now asks for TLS (`sslmode=no-verify`: encrypted, the RDS certificate is not pinned).
- **Lighthouse against a plain-HTTP ingress.** Chrome's HTTPS-Upgrades tried port 443 on the load balancer and Lighthouse reported "no paint". Turning that feature off in the LHCI Chrome flags gave 1.0 for performance, accessibility and SEO on EKS.
- **Windows host.** Git Bash rewrote in-container paths (`/opt/kafka/...`) and compose file paths; Python's static server served `.js` as text/plain from the Windows registry. Both fixed in the scripts.

## Cloud cost

About **USD 0.35** for the whole showcase: the cloud window ran 41 minutes (20:29 to 21:10 UTC, first `terraform apply` to `verify-destroyed.sh` passing). Hourly in ap-southeast-2: EKS control plane 0.10, two t3.large nodes about 0.21, RDS db.t4g.micro about 0.03, one classic load balancer about 0.03, public IPv4 addresses about 0.03; S3, ECR, Secrets Manager and CloudWatch Logs (1-day retention) cost cents. No NAT gateway. `terraform destroy` removed 36 resources and the verification found nothing billable left.

## Reproduce

```bash
pnpm install
bash scripts/dev-up.sh && bash scripts/test-all.sh     # local, every layer
bash scripts/kind-helm.sh                              # the chart on kind
bash scripts/deploy.sh && bash scripts/destroy.sh && bash scripts/verify-destroyed.sh   # AWS, profile deployer
```
