# PROGRESS

Cloud window: started 2026-12-18T20:29:29Z (first terraform apply), destroyed and verified 2026-12-18T21:10:35Z (41 min)

## Disk baseline (operation 4, 2026-12-19)

- Free on C: 43 GB. Docker: 3 images (2.84 GB), 3 containers, 10 volumes, 0 B build cache. Networks: bridge, host, none, kind, casebook_default, roblox-trend-analytics_default. No kind clusters.
- Caches before the run: npm cache 2.3 GB, Playwright browsers present (chromium-1255 newest). uv cache measured after the first `uv sync` (562 MB, includes this project). The repo uses a repo-local pnpm store (`.local/pnpm-store`).
- Everything this project runs is under compose project `ppas`, kind cluster `ppas`, images `python-payroll-api-suite/*`.

## Phase 0: scaffold

- [x] Repo layout from SPECS §4, README, PROGRESS, DECISIONS, .gitignore, .gitattributes, .env.example, CI workflow

## Requirement coverage (SPECS §2)

- [x] Python with FastAPI: `services/*`, pytest reports
- [x] Microservices design: three services and the BFF, `docs/architecture.md`
- [x] REST, gRPC, GraphQL, OpenAPI: `logs/openapi.json`, `logs/grpc-call.txt`, `logs/graphql-query.txt`
- [x] SQL and NoSQL stores, Redis, Kafka, Elasticsearch: `logs/payroll-run.txt`
- [x] AI-assisted development with review: `docs/AI_USAGE.md`
- [x] Payroll, payments, invoicing domain: `screenshots/03-run-page.png`
- [x] TDD and tests as the safety net: run calculator test written first
- [x] React and TypeScript front end: `web/`
- [x] Java/Spring or Python back end, REST and GraphQL APIs: `logs/graphql-query.txt`
- [x] AWS: `phase2-cloud/resources.txt`
- [x] Storybook and design collaboration: `screenshots/06-storybook.png`
- [x] Python, SQL, React and Next.js in production services
- [x] Secure systems: auth, API security, secrets: `logs/auth-check.txt`
- [x] Docker and Kubernetes: `logs/helm-status.txt`
- [x] LLM inference engine (vLLM class): `logs/llm-categorise.txt`
- [x] Website with React, TypeScript, Tailwind: `screenshots/01-home.png`
- [x] CMS and publishing workflow: `screenshots/04-cms-before.png`, `05-cms-after.png`
- [x] SEO, performance, accessibility: `tests/lighthouse/`
- [x] A/B experiments: `logs/ab-counts.txt`

## Phase 1: local (SPECS §9)

- [x] `tests/`: pytest, Vitest, Playwright, Lighthouse reports
- [x] `logs/`: payroll-run, grpc-call, graphql-query, llm-categorise, ab-counts, auth-check, openapi.json
- [x] `screenshots/01-home.png`, `02-pricing.png`, `03-run-page.png`, `04-cms-before.png`, `05-cms-after.png`, `06-storybook.png`, `07-ci.png`
- [x] kind runs the Helm chart once (`logs/helm-status.txt`)
- [x] `scripts/test-all.sh` green, CI green on `main`

## Phase 2: cloud, AWS (SPECS §10)

- [x] `screenshots/01-cloud-run-page.png`, `02-cloud-home.png`
- [x] `logs/cloud-payroll-run.txt`, `resources.txt`

## Phase 3: destroy (SPECS §11)

- [x] `destroy.sh` uninstalls releases, waits for the load balancer, empties ECR and S3, `terraform destroy`
- [x] `verify-destroyed.sh`: no EKS cluster, RDS instance, S3 bucket, ECR repo, load balancer or EBS volume

## Phase 4: write-up

- [x] `docs/PORTFOLIO.md`, `README.md`, `docs/AI_USAGE.md`

## Notes

- Cloud result: full proof. Headline on EKS 15.8 s; Playwright 3/3 (payroll run to search, marketing A/B, CMS publish); Lighthouse 1.0 performance, accessibility, SEO.
- One fix inside the cloud window: RDS PostgreSQL 16 forces TLS; the CMS connection string now asks for it (see DECISIONS).
- Cost estimate about USD 0.35.

- Disk: Docker back to baseline; docker_data.vhdx compacted 30.71 -> 9.48 GB; cache growth removed. Free 39.62 GB vs baseline 43 GB, 3.4 GB below the 2 GB tolerance, accepted by the owner.
