# AI usage

This repository was built with Claude Code (an AI coding agent) working from `CLAUDE.md` and `SPECS.md`. The agent wrote the services, chart, infrastructure, tests and scripts; every piece was run, and the test layers in `scripts/test-all.sh` and CI are what decided whether it was accepted.

## How output was reviewed

- **Tests first where the rules matter.** The run calculator test (`services/tests/unit/test_calculator.py`) was written before `payroll/calculator.py` and pins rounding and per-cost-centre sums.
- **Contracts are checked, not trusted.** The GraphQL schema is snapshot-tested, the four OpenAPI documents are validated, and the gRPC stubs are regenerated and compared with the committed ones.
- **End-to-end proof over reading code.** The headline script and Playwright drive the real stack; a change was accepted only when they passed.
- **Lint and types.** ruff (lint and format) for Python, `tsc --noEmit` for the web app, `helm lint` and `terraform validate` in CI.

## Generated code that a test caught

1. **GraphQL dates.** The first BFF version passed the payroll service's JSON fields straight into Strawberry's `DateTime` fields. The headline script only asked for status and totals, so it passed; the Playwright run-page test asks for `createdAt` and failed with `'str' object has no attribute 'isoformat'`. Fix: parse ISO timestamps into `datetime` in `bff/schema.py` (`_dt`).
2. **CMS publish did not change the live page.** The generated Payload hook called `revalidatePath('/a/pricing')` for each variant. The CMS Playwright test (edit the Growth price in the admin, publish, reload `/pricing`) kept seeing the old price: the call did not drop the cached on-demand ISR entry. Fix: the page data is read through `unstable_cache` tagged `pages`, and the hook calls `revalidateTag('pages')` plus `revalidatePath` on the route pattern (`web/collections/Pages.ts`, `web/lib/pages.ts`). The test now passes on every run.
3. **Runtime proxy.** `/graphql` was first a `rewrites()` entry in `next.config.ts`. In the standalone image the BFF address was frozen at build time and the headline got HTTP 500 (`ECONNREFUSED localhost:8040`). Fix: a route handler that reads `BFF_URL` at request time.
