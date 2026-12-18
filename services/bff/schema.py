"""Strawberry GraphQL schema: the web BFF."""

from datetime import datetime

import strawberry
from sqlalchemy import func, select
from strawberry.fastapi import BaseContext
from strawberry.types import Info

from bff import clients
from common import auth
from common.config import settings
from common.db import CtaClick, sessions


class Context(BaseContext):
    def __init__(self, token: str | None, client_ip: str):
        super().__init__()
        self.token = token
        self.client_ip = client_ip

    def bearer(self) -> str:
        if not self.token:
            raise PermissionError("not authenticated: log in first")
        try:
            auth.verify(self.token.split(" ", 1)[1])
        except Exception as exc:
            raise PermissionError("not authenticated: invalid token") from exc
        return self.token


@strawberry.type
class Totals:
    currency: str
    gross_minor: int
    tax_minor: int
    net_minor: int
    employer_minor: int


@strawberry.type
class InvoiceLine:
    text: str
    amount_minor: int
    category: str
    source: str


@strawberry.type
class Invoice:
    id: str
    cost_centre: str
    total_minor: int
    currency: str
    lines: list[InvoiceLine]


@strawberry.type
class Run:
    id: str
    period: str
    status: str
    payslips: int
    totals: Totals | None
    created_at: datetime
    completed_at: datetime | None
    invoiced_at: datetime | None
    invoices: list[Invoice]


@strawberry.type
class InvoiceHit:
    invoice_id: str
    run_id: str
    cost_centre: str
    total_minor: int
    currency: str
    categories: list[str]
    score: float | None
    highlight: list[str]
    lines: list[InvoiceLine]


@strawberry.type
class Facet:
    key: str
    count: int


@strawberry.type
class SearchResult:
    total: int
    hits: list[InvoiceHit]
    category_facets: list[Facet]


@strawberry.type
class CtaCount:
    variant: str
    clicks: int


@strawberry.type
class Session:
    token: str
    user: str


def _dt(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


def _run(doc: dict) -> Run:
    totals = Totals(**doc["totals"]) if doc.get("totals") else None
    invoices = [
        Invoice(
            id=i["id"],
            cost_centre=i["cost_centre"],
            total_minor=i["total_minor"],
            currency=i["currency"],
            lines=[InvoiceLine(**ln) for ln in i["lines"]],
        )
        for i in doc.get("invoices", [])
    ]
    return Run(
        id=doc["id"],
        period=doc["period"],
        status=doc["status"],
        payslips=doc["payslips"],
        totals=totals,
        created_at=_dt(doc["created_at"]),
        completed_at=_dt(doc["completed_at"]),
        invoiced_at=_dt(doc["invoiced_at"]),
        invoices=invoices,
    )


@strawberry.type
class Query:
    @strawberry.field
    async def run(self, info: Info[Context, None], id: strawberry.ID) -> Run | None:
        return _run(await clients.run_with_invoices(str(id), info.context.bearer()))

    @strawberry.field
    async def runs(self, info: Info[Context, None]) -> list[Run]:
        docs = await clients.get_json(f"{settings().payroll_url}/payroll/runs", info.context.bearer())
        return [_run(d) for d in docs]

    @strawberry.field
    async def search_invoices(
        self, info: Info[Context, None], q: str | None = None, category: str | None = None, run_id: str | None = None
    ) -> SearchResult:
        doc = await clients.get_json(
            f"{settings().search_url}/search", info.context.bearer(), q=q, category=category, run_id=run_id
        )
        hits = [
            InvoiceHit(
                invoice_id=h["invoice_id"],
                run_id=h["run_id"],
                cost_centre=h["cost_centre"],
                total_minor=h["total_minor"],
                currency=h["currency"],
                categories=h["categories"],
                score=h.get("score"),
                highlight=h.get("highlight", []),
                lines=[InvoiceLine(**ln) for ln in h["lines"]],
            )
            for h in doc["hits"]
        ]
        return SearchResult(
            total=doc["total"], hits=hits, category_facets=[Facet(**f) for f in doc["facets"]["category"]]
        )

    @strawberry.field
    async def cta_counts(self) -> list[CtaCount]:
        async with sessions()() as db:
            rows = (
                await db.execute(
                    select(CtaClick.variant, func.count()).group_by(CtaClick.variant).order_by(CtaClick.variant)
                )
            ).all()
        return [CtaCount(variant=v, clicks=n) for v, n in rows]


@strawberry.type
class Mutation:
    @strawberry.mutation
    async def login(self, info: Info[Context, None], username: str, password: str) -> Session:
        cfg = settings()
        if not await clients.allow("login", info.context.client_ip, cfg.login_limit_per_minute):
            raise PermissionError("too many login attempts, try again in a minute")
        if username != cfg.demo_user or password != cfg.demo_password:
            raise PermissionError("invalid credentials")
        return Session(token=auth.issue(username), user=username)

    @strawberry.mutation
    async def start_run(self, info: Info[Context, None], period: str) -> Run:
        doc = await clients.post_json(
            f"{settings().payroll_url}/payroll/runs", info.context.bearer(), {"period": period}
        )
        return _run(doc)

    @strawberry.mutation
    async def cta_click(self, variant: str) -> bool:
        if variant not in ("A", "B"):
            raise ValueError("variant must be A or B")
        async with sessions()() as db:
            db.add(CtaClick(variant=variant))
            await db.commit()
        return True


schema = strawberry.Schema(query=Query, mutation=Mutation)
