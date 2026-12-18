"""Payroll run: payslips in PostgreSQL, PDFs in S3, then `payroll.run.completed` on Kafka."""

import asyncio
import logging

from sqlalchemy import func, select

from common import kafka
from common.db import CountryRate, Employee, PayrollRun, Payslip, sessions, utcnow
from common.logs import log
from common.storage import payslip_pdf, put_pdf
from payroll.calculator import compute_payslip

logger = logging.getLogger("payroll")


async def run_payroll(period: str, producer) -> PayrollRun:
    async with sessions()() as db:
        run = PayrollRun(period=period, status="running")
        db.add(run)
        await db.flush()
        rows = (await db.execute(select(Employee, CountryRate).join(CountryRate))).all()
        slips, event_employees, uploads = [], [], []
        for emp, rate in rows:
            calc = compute_payslip(emp.salary_minor, rate.tax_rate_bp, rate.employer_rate_bp)
            key = f"payslips/{period}/{run.id}/{emp.id}.pdf"
            slips.append(
                Payslip(
                    run_id=run.id,
                    employee_id=emp.id,
                    gross_minor=calc.gross_minor,
                    tax_minor=calc.tax_minor,
                    net_minor=calc.net_minor,
                    employer_minor=calc.employer_minor,
                    currency=emp.currency,
                    pdf_key=key,
                )
            )
            pdf = payslip_pdf(emp.name, period, calc.gross_minor, calc.tax_minor, calc.net_minor, emp.currency)
            uploads.append(put_pdf(key, pdf))
            event_employees.append(
                {
                    "id": emp.id,
                    "name": emp.name,
                    "country": emp.country,
                    "cost_centre": emp.cost_centre,
                    "currency": emp.currency,
                    "gross_minor": calc.gross_minor,
                    "tax_minor": calc.tax_minor,
                    "net_minor": calc.net_minor,
                    "employer_minor": calc.employer_minor,
                }
            )
        sem = asyncio.Semaphore(10)

        async def bounded(coro):
            async with sem:
                await coro

        await asyncio.gather(*(bounded(u) for u in uploads))
        db.add_all(slips)
        run.status = "completed"
        run.completed_at = utcnow()
        await db.commit()

    event = {"run_id": run.id, "period": period, "employees": event_employees}
    await producer.send_and_wait(kafka.RUN_COMPLETED, event, key=run.id)
    log(
        logger,
        "payroll run completed",
        run_id=run.id,
        period=period,
        payslips=len(slips),
        pdfs_uploaded=len(uploads),
        event=kafka.RUN_COMPLETED,
    )
    return run


async def run_summary(run_id: str) -> dict | None:
    async with sessions()() as db:
        run = await db.get(PayrollRun, run_id)
        if run is None:
            return None
        agg = (
            await db.execute(
                select(
                    func.count(Payslip.id),
                    func.sum(Payslip.gross_minor),
                    func.sum(Payslip.tax_minor),
                    func.sum(Payslip.net_minor),
                    func.sum(Payslip.employer_minor),
                    func.min(Payslip.currency),
                ).where(Payslip.run_id == run_id)
            )
        ).one()
    count, gross, tax, net, employer, currency = agg
    totals = None
    if count:
        totals = {
            "currency": currency,
            "gross_minor": gross,
            "tax_minor": tax,
            "net_minor": net,
            "employer_minor": employer,
        }
    return {
        "id": run.id,
        "period": run.period,
        "status": run.status,
        "payslips": count,
        "totals": totals,
        "created_at": run.created_at,
        "completed_at": run.completed_at,
        "invoiced_at": run.invoiced_at,
    }
