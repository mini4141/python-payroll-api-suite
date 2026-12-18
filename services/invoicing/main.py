"""invoicing service: gRPC `InvoicingService` on :50051 and a small REST API (OpenAPI) on :8000."""

import os
from contextlib import asynccontextmanager

import grpc
import httpx
from fastapi import Depends, FastAPI
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from common import kafka
from common.auth import require_user
from common.db import Invoice, sessions
from common.health import router as health
from common.logs import setup
from invoicing.categorise import categorise
from invoicing.service import InvoicingServicer
from payrollsuite.invoicing.v1 import invoicing_pb2_grpc as pb_grpc

logger = setup("invoicing")
state: dict = {}


@asynccontextmanager
async def lifespan(_: FastAPI):
    producer = kafka.producer()
    await producer.start()
    http = httpx.AsyncClient()
    server = grpc.aio.server()
    pb_grpc.add_InvoicingServiceServicer_to_server(InvoicingServicer(http, producer), server)
    server.add_insecure_port(f"[::]:{os.environ.get('GRPC_PORT', '50051')}")
    await server.start()
    state["http"] = http
    yield
    await server.stop(grace=5)
    await http.aclose()
    await producer.stop()


app = FastAPI(
    title="invoicing",
    version="1.0.0",
    description="Invoices per cost centre with LLM line categories.",
    lifespan=lifespan,
)
app.include_router(health)


class LineOut(BaseModel):
    text: str
    amount_minor: int
    category: str
    source: str


class InvoiceOut(BaseModel):
    id: str
    run_id: str
    period: str
    cost_centre: str
    total_minor: int
    currency: str
    lines: list[LineOut]


class CategoriseIn(BaseModel):
    text: str


class CategoriseOut(BaseModel):
    text: str
    category: str
    source: str


@app.get("/invoices", response_model=list[InvoiceOut], tags=["invoicing"])
async def invoices(run_id: str, _user: dict = Depends(require_user)):
    async with sessions()() as db:
        rows = (
            (
                await db.execute(
                    select(Invoice)
                    .options(selectinload(Invoice.lines))
                    .where(Invoice.run_id == run_id)
                    .order_by(Invoice.cost_centre)
                )
            )
            .scalars()
            .all()
        )
    return [
        InvoiceOut(
            id=i.id,
            run_id=i.run_id,
            period=i.period,
            cost_centre=i.cost_centre,
            total_minor=i.total_minor,
            currency=i.currency,
            lines=[LineOut.model_validate(ln, from_attributes=True) for ln in i.lines],
        )
        for i in rows
    ]


@app.post("/categorise", response_model=CategoriseOut, tags=["invoicing"])
async def categorise_one(body: CategoriseIn, _user: dict = Depends(require_user)):
    category, source = await categorise(body.text, state["http"])
    return CategoriseOut(text=body.text, category=category, source=source)
