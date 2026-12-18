"""payroll service: REST (OpenAPI) for payroll runs, plus the Kafka -> gRPC invoicer."""

import asyncio
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import select

from common import kafka
from common.auth import require_user
from common.db import Employee, PayrollRun, Payslip, sessions
from common.health import router as health
from common.logs import setup
from payroll import invoicer
from payroll.schemas import PayslipOut, RunOut, RunRequest
from payroll.service import run_payroll, run_summary

logger = setup("payroll")
state: dict = {}


@asynccontextmanager
async def lifespan(_: FastAPI):
    producer = kafka.producer()
    await producer.start()
    state["producer"] = producer
    stop = asyncio.Event()
    task = asyncio.create_task(invoicer.consume_forever(stop))
    yield
    stop.set()
    task.cancel()
    await producer.stop()


app = FastAPI(
    title="payroll",
    version="1.0.0",
    description="Runs a monthly payroll and emits payroll.run.completed.",
    lifespan=lifespan,
)
app.include_router(health)


@app.post("/payroll/runs", response_model=RunOut, status_code=201, tags=["payroll"])
async def create_run(body: RunRequest, _user: dict = Depends(require_user)):
    run = await run_payroll(body.period, state["producer"])
    return await run_summary(run.id)


@app.get("/payroll/runs", response_model=list[RunOut], tags=["payroll"])
async def list_runs(_user: dict = Depends(require_user)):
    async with sessions()() as db:
        ids = (await db.execute(select(PayrollRun.id).order_by(PayrollRun.created_at.desc()).limit(10))).scalars()
        ids = list(ids)
    return [await run_summary(i) for i in ids]


@app.get("/payroll/runs/{run_id}", response_model=RunOut, tags=["payroll"])
async def get_run(run_id: str, _user: dict = Depends(require_user)):
    summary = await run_summary(run_id)
    if summary is None:
        raise HTTPException(404, "run not found")
    return summary


@app.get("/payroll/runs/{run_id}/payslips", response_model=list[PayslipOut], tags=["payroll"])
async def payslips(run_id: str, _user: dict = Depends(require_user)):
    async with sessions()() as db:
        rows = (
            await db.execute(
                select(Payslip, Employee).join(Employee).where(Payslip.run_id == run_id).order_by(Employee.name)
            )
        ).all()
    return [
        PayslipOut(
            id=p.id,
            employee=e.name,
            country=e.country,
            cost_centre=e.cost_centre,
            gross_minor=p.gross_minor,
            tax_minor=p.tax_minor,
            net_minor=p.net_minor,
            currency=p.currency,
            pdf_key=p.pdf_key,
        )
        for p, e in rows
    ]
