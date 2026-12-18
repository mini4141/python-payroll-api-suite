# Python Payroll API Suite

[![ci](https://github.com/mini4141/python-payroll-api-suite/actions/workflows/ci.yml/badge.svg)](https://github.com/mini4141/python-payroll-api-suite/actions/workflows/ci.yml)

A payroll and invoicing product for teams employed in several countries. Three **FastAPI** microservices (payroll, invoicing, search) talk over **REST (OpenAPI)**, **gRPC** and **Kafka**; a **Strawberry GraphQL** BFF serves a **Next.js 15** app; a local **llama.cpp** model categorises every invoice line; **Elasticsearch** makes invoices searchable; **Payload CMS** drives the marketing pages, with an A/B test on the call to action. It runs on Docker Compose and kind locally and on **EKS** in AWS.

**Headline:** `POST /payroll/runs` for 50 employees ends as categorised, searchable invoices on screen in about 10 seconds (limit: one minute).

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

Flow: `POST /payroll/runs` -> payslips in PostgreSQL and PDFs in S3 -> Kafka `payroll.run.completed` -> invoicing over gRPC (one invoice per cost centre) -> LLM line categories (5 s timeout, keyword fallback, source stored) -> Kafka `invoice.issued` -> Elasticsearch -> GraphQL -> Next.js run and search pages.

## Stack

| Area | Technology |
|---|---|
| Services | Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2 + Alembic, grpcio + buf, Strawberry GraphQL, aiokafka |
| Data | PostgreSQL 16, Redis 7 (cache, rate limit), Elasticsearch 8, Apache Kafka 3.9 |
| AI inference | llama.cpp server, Qwen2.5-0.5B-Instruct GGUF, OpenAI-compatible API with JSON-schema output |
| Web | Next.js 15 (App Router), React 19, TypeScript, Tailwind CSS 4, Storybook 9, Payload CMS 3 |
| Tests | pytest, Testcontainers, Vitest, Playwright, Lighthouse CI |
| Platform | Docker, kind, EKS, Helm, Terraform, GitHub Actions |
| AWS | EKS, ECR, RDS PostgreSQL, S3, Secrets Manager, CloudWatch Logs |

## Repository

```
services/   payroll, invoicing, search, bff (FastAPI), common (models, auth, Kafka), alembic, tests
proto/      payrollsuite/invoicing/v1/invoicing.proto (buf)
web/        Next.js app: (marketing) CMS pages, (app) run and search pages, (payload) admin, components + Storybook
charts/     payroll-suite Helm chart (kind and EKS)
infra/      Terraform for AWS
scripts/    dev-up, dev-down, seed, test-all, headline, kind-helm, capture-proof, deploy, destroy, verify-destroyed
tests/      e2e (Playwright), lighthouse (LHCI budgets)
proof/      screenshots, logs and test reports per phase
```

## Quickstart (local)

Needs Docker Desktop, uv, Node 22+ with pnpm, buf.

```bash
pnpm install
bash scripts/dev-up.sh       # compose project `ppas`, builds images, seeds 50 employees, CMS pages and admin
bash scripts/headline.sh     # the timed 50-employee run
bash scripts/test-all.sh     # every local test layer
bash scripts/dev-down.sh --volumes
```

Web on http://localhost:3410 (marketing), `/app` (payroll app, user `demo@payroll.local`, password `DEMO_PASSWORD` in `.env`), `/admin` (Payload, `admin@payroll.local` / `CMS_ADMIN_PASSWORD`).

## Deploy and destroy (AWS)

```bash
bash scripts/deploy.sh             # terraform apply, images to ECR, Helm on EKS, tests and proof against the ingress
bash scripts/destroy.sh            # Helm uninstall (load balancer goes), empty ECR and S3, terraform destroy
bash scripts/verify-destroyed.sh   # exits non-zero if anything billable is left
```

Runs from this machine with the AWS profile `deployer` in `ap-southeast-2`. CI only builds and tests.

## Proof and write-up

- [proof/README.md](proof/README.md): every artifact and what it proves
- [docs/PORTFOLIO.md](docs/PORTFOLIO.md): problem, architecture, what was hard, cost, how to reproduce
- [docs/DECISIONS.md](docs/DECISIONS.md), [docs/AI_USAGE.md](docs/AI_USAGE.md)
