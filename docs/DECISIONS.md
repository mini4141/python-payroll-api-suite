# Decisions

One line each: date, decision, reason.

- 2026-12-19: One Python image (`services/`, one uv lockfile) for payroll, invoicing, search, bff and the migrate job; the command picks the service. Smaller build and one dependency set to patch.
- 2026-12-19: Python 3.12.12 through uv (host default is 3.14); Node 24.12 on the host, Node 22.21 in the web image (spec asks Node 22). Nothing installed with winget.
- 2026-12-19: Proto package `payrollsuite.invoicing.v1` (buf STANDARD lint); Python stubs generated with `grpcio-tools` (`buf generate` would need remote plugins) and committed.
- 2026-12-19: Payroll's own Kafka consumer reads `payroll.run.completed` and calls invoicing over gRPC per cost centre, so the event is part of the chain (SPECS §1 flow).
- 2026-12-19: S3 stand-in is LocalStack 4.9.2 (S3 only) instead of MinIO: MinIO no longer publishes images on Docker Hub or Quay. Same boto3 code, only the endpoint differs.
- 2026-12-19: Kafka 3.9.1 (apache/kafka, KRaft single node) with aiokafka 0.15; Elasticsearch 8.19.26 with security off locally and in the cluster (private service only).
- 2026-12-19: LLM: llama.cpp server `server-v1.2.0` with Qwen2.5-0.5B-Instruct Q4_K_M (about 400 MB, pulled with `-hf`), JSON-schema constrained output (one of five categories), 4 parallel slots.
- 2026-12-19: All employees are paid in EUR (seven euro-area countries) so one run has one currency; money stays integer minor units with an ISO code.
- 2026-12-19: Next.js 15.4.11 (Payload 3.97 accepts 15.4.11+ in the 15.x line), React 19.2.9, Tailwind 4.1, Storybook 9.1 (react-vite), Vitest 4.0, TypeScript 5.9.
- 2026-12-19: Payload CMS runs inside the Next.js app (Payload 3 is Next-native); database `cms` on the same PostgreSQL; schema from a committed Payload migration applied on start (`prodMigrations`); admin user and pages seeded in `onInit`.
- 2026-12-19: A/B test: middleware assigns `cta_variant` (cookie) and rewrites `/` and `/pricing` to `/a/...` or `/b/...`, so both variants stay cacheable static pages; publishing in Payload calls `revalidatePath` for both.
- 2026-12-19: Marketing pages render on first request and are cached (no database at build time, so the image builds anywhere).
- 2026-12-19: `/graphql` on the web origin is a route handler proxying to the BFF (Next rewrites are frozen at build time in standalone output).
- 2026-12-19: Local host ports moved off the defaults (Postgres 15433, web 3410, ES 59200, Kafka 59092, llama 58080) because other projects on this PC hold 5432, 55432 and 3000.
- 2026-12-19: pnpm 12 `minimumReleaseAge` kept; Playwright 1.65.2 and LHCI 0.17.0 because the newest releases are under a day old.
- 2026-12-19: Kept Qwen2.5-0.5B (CPU, about 400 MB) although it mislabels unfamiliar lines in the proof log ("Pension scheme employer top-up" -> fees, "Office plants" -> benefits). The product's own lines are categorised correctly (20/20); a 1.5B model would be more accurate but too slow for 20 lines in under a minute on a t3.large. Documented, not hidden.
- 2026-12-19: kind needs the compose stack stopped: with both running, the kind control plane lost leader election (kube-controller-manager crash loop) during the startup CPU surge.
- 2026-12-19: Storybook (Vite) forced to the automatic JSX runtime: tsconfig keeps `jsx: preserve` for Next.js, which made stories fail with `React is not defined`.
- 2026-12-19: CMS connection to RDS uses `sslmode=no-verify` (TLS on, certificate not pinned): RDS PostgreSQL 16 forces TLS and node-postgres does not negotiate it. Pinning the RDS CA bundle is the production step.
- 2026-12-19: LHCI Chrome runs with `--disable-features=HttpsUpgrades,HttpsFirstBalancedModeAutoEnable`: the showcase ingress has no TLS listener and Chrome otherwise upgraded the URL and painted nothing (NO_FCP).
- 2026-12-19: One Secrets Manager secret holds the pods' env as KEY=VALUE lines; an aws-cli init container writes it to an in-memory volume through IRSA, and the containers source it at start (no External Secrets operator to install and remove).
