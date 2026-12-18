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

## Phase 2: cloud (AWS ap-southeast-2, EKS)

- `phase2-cloud/resources.txt`: Terraform state list and describe calls: EKS 1.35 with 2 x t3.large, RDS PostgreSQL 16 db.t4g.micro (private, single AZ), S3 payslip PDFs, ECR images, Secrets Manager, IRSA annotations, the classic load balancer, every pod.
- `phase2-cloud/logs/cloud-payroll-run.txt`: the headline through the ingress on EKS: 50 payslips -> 5 invoices -> 20 categorised lines -> searchable in 15.8 s.
- `phase2-cloud/logs/cloudwatch-sample.txt`: Fluent Bit -> CloudWatch Logs: the run moving through payroll, gRPC invoicing, the LLM and the indexer.
- `phase2-cloud/logs/pods.txt`: the CMS database init, the migrate job seed and invoicing logs, all reading their secrets from Secrets Manager through IRSA.
- `phase2-cloud/logs/deploy.txt`: the whole `deploy.sh` run (redacted).
- `phase2-cloud/tests/playwright.xml`, `playwright-report/`: the three Playwright flows against EKS.
- `phase2-cloud/tests/lighthouse/`, `lighthouse.txt`: Lighthouse on EKS: performance, accessibility and SEO 1.0 on `/` and `/pricing`.
- `phase2-cloud/screenshots/01-cloud-run-page.png`: the run page on EKS (invoiced in 7.1 s).
- `phase2-cloud/screenshots/02-cloud-home.png`: the CMS home page on EKS.
- `phase2-cloud/screenshots/cloud-*.png`: pricing, search and the CMS publish before, during and after on EKS.

## Phase 3: destroy

- `phase3-destroy/destroy.txt`: Helm releases uninstalled first (the load balancer goes with the ingress Service), ECR and S3 emptied, `terraform destroy` of 36 resources.
- `phase3-destroy/verify-destroyed.txt`: no EKS cluster, RDS instance, S3 bucket, ECR repository, VPC, load balancer, EBS volume, EC2 instance, NAT gateway, secret or log group left; the tagging API lists nothing. Exit 0.
