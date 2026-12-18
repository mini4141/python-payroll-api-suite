"""Calls Invoicing.IssueInvoice once over gRPC and prints request and response (proof: logs/grpc-call.txt)."""

import asyncio
import os

import grpc
from google.protobuf import text_format

from payrollsuite.invoicing.v1 import invoicing_pb2 as pb
from payrollsuite.invoicing.v1 import invoicing_pb2_grpc as pb_grpc


async def main() -> None:
    target = os.environ.get("INVOICING_GRPC", "localhost:50051")
    req = pb.IssueInvoiceRequest(
        run_id="grpc-contract-demo",
        period="2026-12",
        cost_centre="Demo",
        lines=[
            pb.InvoiceLine(
                text="Gross salaries, Demo team (2 employees)", amount=pb.Money(amount_minor=1_200_000, currency="EUR")
            ),
            pb.InvoiceLine(text="Pension scheme employer top-up", amount=pb.Money(amount_minor=36_000, currency="EUR")),
            pb.InvoiceLine(text="Payroll bureau monthly charge", amount=pb.Money(amount_minor=39_800, currency="EUR")),
        ],
    )
    print(f"--> {target} payrollsuite.invoicing.v1.InvoicingService/IssueInvoice")
    print(text_format.MessageToString(req))
    async with grpc.aio.insecure_channel(target) as channel:
        resp = await pb_grpc.InvoicingServiceStub(channel).IssueInvoice(req, timeout=30)
    print("<-- OK")
    print(text_format.MessageToString(resp))


if __name__ == "__main__":
    asyncio.run(main())
