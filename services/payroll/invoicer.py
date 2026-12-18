"""Consumes `payroll.run.completed` and asks invoicing (gRPC) for one invoice per cost centre."""

import asyncio
import logging

import grpc

from common import kafka
from common.config import settings
from common.db import PayrollRun, sessions, utcnow
from common.logs import log
from payroll.calculator import Payslip, invoice_lines_for
from payrollsuite.invoicing.v1 import invoicing_pb2 as pb
from payrollsuite.invoicing.v1 import invoicing_pb2_grpc as pb_grpc

logger = logging.getLogger("payroll.invoicer")


async def issue_invoices(event: dict, stub) -> int:
    employees = event["employees"]
    currency = employees[0]["currency"] if employees else "EUR"
    slips = [
        (e["cost_centre"], Payslip(e["gross_minor"], e["tax_minor"], e["net_minor"], e["employer_minor"]))
        for e in employees
    ]
    by_cc = invoice_lines_for(slips, currency)

    async def one(cc, lines):
        req = pb.IssueInvoiceRequest(
            run_id=event["run_id"],
            period=event["period"],
            cost_centre=cc,
            lines=[
                pb.InvoiceLine(text=ln.text, amount=pb.Money(amount_minor=ln.amount_minor, currency=currency))
                for ln in lines
            ],
        )
        resp = await stub.IssueInvoice(req, timeout=60)
        log(
            logger,
            "invoice issued over gRPC",
            run_id=event["run_id"],
            cost_centre=cc,
            invoice_id=resp.invoice_id,
            total_minor=resp.total.amount_minor,
            lines=len(resp.lines),
        )

    await asyncio.gather(*(one(cc, lines) for cc, lines in by_cc.items()))
    async with sessions()() as db:
        run = await db.get(PayrollRun, event["run_id"])
        if run:
            run.status = "invoiced"
            run.invoiced_at = utcnow()
            await db.commit()
    return len(by_cc)


async def consume_forever(stop: asyncio.Event) -> None:
    while not stop.is_set():
        consumer = kafka.consumer("payroll-invoicer", kafka.RUN_COMPLETED)
        try:
            await consumer.start()
            async with grpc.aio.insecure_channel(settings().invoicing_grpc) as channel:
                stub = pb_grpc.InvoicingServiceStub(channel)
                async for msg in consumer:
                    await issue_invoices(msg.value, stub)
                    await consumer.commit()
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("invoicer loop failed; retrying in 3s")
            await asyncio.sleep(3)
        finally:
            await consumer.stop()
