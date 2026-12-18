# PROGRESS

Cloud window: not started

## Disk baseline (operation 4, 2026-12-19)

- Free on C: 43 GB. Docker: 3 images (2.84 GB), 3 containers, 10 volumes, 0 B build cache. Networks: bridge, host, none, kind, casebook_default, roblox-trend-analytics_default. No kind clusters.
- Caches before the run: npm cache 2.3 GB, Playwright browsers present (chromium-1255 newest). uv cache measured after the first `uv sync` (562 MB, includes this project). The repo uses a repo-local pnpm store (`.local/pnpm-store`).
- Everything this project runs is under compose project `ppas`, kind cluster `ppas`, images `python-payroll-api-suite/*`.

## Phase 0: scaffold

- [x] Repo layout from SPECS §4, README, PROGRESS, DECISIONS, .gitignore, .gitattributes, .env.example, CI workflow

## Requirement coverage (SPECS §2)

- [ ] Python with FastAPI: `services/*`, pytest reports
- [ ] Microservices design: three services and the BFF, `docs/architecture.md`
- [ ] REST, gRPC, GraphQL, OpenAPI: `logs/openapi.json`, `logs/grpc-call.txt`, `logs/graphql-query.txt`
- [ ] SQL and NoSQL stores, Redis, Kafka, Elasticsearch: `logs/payroll-run.txt`
- [ ] AI-assisted development with review: `docs/AI_USAGE.md`
- [ ] Payroll, payments, invoicing domain: `screenshots/03-run-page.png`
- [ ] TDD and tests as the safety net: run calculator test written first
- [ ] React and TypeScript front end: `web/`
- [ ] Java/Spring or Python back end, REST and GraphQL APIs: `logs/graphql-query.txt`
- [ ] AWS: `phase2-cloud/resources.txt`
- [ ] Storybook and design collaboration: `screenshots/06-storybook.png`
- [ ] Python, SQL, React and Next.js in production services
- [ ] Secure systems: auth, API security, secrets: `logs/auth-check.txt`
- [ ] Docker and Kubernetes: `logs/helm-status.txt`
- [ ] LLM inference engine (vLLM class): `logs/llm-categorise.txt`
- [ ] Website with React, TypeScript, Tailwind: `screenshots/01-home.png`
- [ ] CMS and publishing workflow: `screenshots/04-cms-before.png`, `05-cms-after.png`
- [ ] SEO, performance, accessibility: `tests/lighthouse/`
- [ ] A/B experiments: `logs/ab-counts.txt`

## Phase 1: local (SPECS §9)

- [ ] `tests/`: pytest, Vitest, Playwright, Lighthouse reports
- [ ] `logs/`: payroll-run, grpc-call, graphql-query, llm-categorise, ab-counts, auth-check, openapi.json
- [ ] `screenshots/01-home.png`, `02-pricing.png`, `03-run-page.png`, `04-cms-before.png`, `05-cms-after.png`, `06-storybook.png`, `07-ci.png`
- [ ] kind runs the Helm chart once (`logs/helm-status.txt`)
- [ ] `scripts/test-all.sh` green, CI green on `main`

## Phase 2: cloud, AWS (SPECS §10)

- [ ] `screenshots/01-cloud-run-page.png`, `02-cloud-home.png`
- [ ] `logs/cloud-payroll-run.txt`, `resources.txt`

## Phase 3: destroy (SPECS §11)

- [ ] `destroy.sh` uninstalls releases, waits for the load balancer, empties ECR and S3, `terraform destroy`
- [ ] `verify-destroyed.sh`: no EKS cluster, RDS instance, S3 bucket, ECR repo, load balancer or EBS volume

## Phase 4: write-up

- [ ] `docs/PORTFOLIO.md`, `README.md`, `docs/AI_USAGE.md`
