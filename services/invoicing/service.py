"""IssueInvoice: categorise lines, store the invoice, publish `invoice.issued`."""

import asyncio
import logging

import httpx

from common import kafka
from common.db import Invoice, InvoiceLine, sessions
from common.logs import log
from invoicing.categorise import categorise
from payrollsuite.invoicing.v1 import invoicing_pb2 as pb
from payrollsuite.invoicing.v1 import invoicing_pb2_grpc as pb_grpc

logger = logging.getLogger("invoicing")


async def issue(req: pb.IssueInvoiceRequest, http: httpx.AsyncClient, producer) -> pb.IssueInvoiceResponse:
    currency = req.lines[0].amount.currency if req.lines else "EUR"
    results = await asyncio.gather(*(categorise(line.text, http) for line in req.lines))
    async with sessions()() as db:
        invoice = Invoice(
            run_id=req.run_id,
            period=req.period,
            cost_centre=req.cost_centre,
            currency=currency,
            total_minor=sum(line.amount.amount_minor for line in req.lines),
        )
        db.add(invoice)
        await db.flush()
        lines = [
            InvoiceLine(
                invoice_id=invoice.id,
                position=i,
                text=line.text,
                amount_minor=line.amount.amount_minor,
                category=cat,
                source=src,
            )
            for i, (line, (cat, src)) in enumerate(zip(req.lines, results, strict=True))
        ]
        db.add_all(lines)
        await db.commit()
    event = {
        "invoice_id": invoice.id,
        "run_id": req.run_id,
        "period": req.period,
        "cost_centre": req.cost_centre,
        "currency": currency,
        "total_minor": invoice.total_minor,
        "lines": [
            {"text": ln.text, "amount_minor": ln.amount_minor, "category": ln.category, "source": ln.source}
            for ln in lines
        ],
    }
    await producer.send_and_wait(kafka.INVOICE_ISSUED, event, key=req.run_id)
    log(
        logger,
        "invoice stored and published",
        invoice_id=invoice.id,
        run_id=req.run_id,
        cost_centre=req.cost_centre,
        total_minor=invoice.total_minor,
        event=kafka.INVOICE_ISSUED,
    )
    return pb.IssueInvoiceResponse(
        invoice_id=invoice.id,
        total=pb.Money(amount_minor=invoice.total_minor, currency=currency),
        lines=[
            pb.CategorisedLine(
                text=ln.text,
                amount=pb.Money(amount_minor=ln.amount_minor, currency=currency),
                category=ln.category,
                source=ln.source,
            )
            for ln in lines
        ],
    )


class InvoicingServicer(pb_grpc.InvoicingServiceServicer):
    def __init__(self, http: httpx.AsyncClient, producer):
        self.http, self.producer = http, producer

    async def IssueInvoice(self, request, context):  # noqa: N802 (gRPC method name)
        return await issue(request, self.http, self.producer)
