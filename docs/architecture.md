# Architecture

Three FastAPI microservices and a GraphQL BFF, each with one job, talking over the protocol that suits the call.

| Component | Owns | Talks to |
|---|---|---|
| `payroll` | employees, country rates, runs, payslips (PostgreSQL), payslip PDFs (S3) | REST in; Kafka out (`payroll.run.completed`); its own consumer calls invoicing over gRPC |
| `invoicing` | invoices and lines (PostgreSQL) | gRPC in (`InvoicingService.IssueInvoice`); llama.cpp (HTTP, OpenAI API); Kafka out (`invoice.issued`) |
| `search` | `invoices` and `employees` indexes (Elasticsearch) | Kafka in (both topics); REST in (`GET /search`) |
| `bff` | nothing durable; Redis cache and rate limits; CTA clicks table | GraphQL in; REST out to payroll, invoicing and search |
| `web` | Payload CMS pages and users (database `cms`) | Next.js pages, Payload admin and REST; `/graphql` proxy to the BFF |

## Why each protocol

- **REST + OpenAPI** for the public, resource-shaped calls (`POST /payroll/runs`, `GET /search`), so any client can read the contract.
- **gRPC** between payroll and invoicing: a typed, internal request with repeated money lines; the proto is linted with buf and the stubs are checked against it in CI.
- **Kafka** for facts other services react to. Search never calls payroll or invoicing; it rebuilds its index from the two topics. Consumers commit offsets only after the work is done (at-least-once; indexing is idempotent by document id).
- **GraphQL** as the BFF so the run page gets the run, its totals and every invoice line in one round trip.

## Sequence of a run

```mermaid
sequenceDiagram
  participant U as Next.js run page
  participant B as BFF (GraphQL)
  participant P as payroll
  participant K as Kafka
  participant I as invoicing
  participant L as llama.cpp
  participant S as search
  participant E as Elasticsearch
  U->>B: startRun(period)
  B->>P: POST /payroll/runs (JWT)
  P->>P: 50 payslips (integer minor units), PDFs to S3
  P->>K: payroll.run.completed
  P-->>B: run (completed)
  K->>P: invoicer consumer
  P->>I: IssueInvoice x 5 cost centres (gRPC)
  I->>L: categorise each line (5 s timeout, keyword fallback)
  I->>K: invoice.issued
  K->>S: indexer consumer
  S->>E: index invoice + employees
  U->>B: run(id) every second (Redis cache)
  B-->>U: status invoiced, totals, categorised lines
```

## Money and rules

Integer minor units with an ISO currency everywhere (`*_minor` columns, `int64` in protobuf). One flat income tax and one flat employer rate per country from `country_rates`; rounding half up in integers (`payroll/calculator.py`, written test-first). No real tax rules.

## Security

JWT (HS256) issued by the BFF login and checked by every REST API; Redis fixed-window rate limits on login (5/min per client) and GraphQL (600/min). Secrets come from a gitignored `.env` locally and from Secrets Manager on AWS (an init container reads them through IRSA). Databases are private; only the ingress is public.
