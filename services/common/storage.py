"""Payslip PDFs to S3 (LocalStack locally, real S3 on AWS through IRSA)."""

import asyncio

import boto3
from botocore.config import Config
from fpdf import FPDF

from common.config import settings

_client = None


def s3():
    global _client
    if _client is None:
        cfg = settings()
        _client = boto3.client(
            "s3",
            region_name=cfg.aws_region,
            endpoint_url=cfg.s3_endpoint or None,
            config=Config(max_pool_connections=20, retries={"max_attempts": 3}),
        )
    return _client


def ensure_bucket() -> None:
    cfg = settings()
    try:
        s3().head_bucket(Bucket=cfg.s3_bucket)
    except Exception:
        s3().create_bucket(Bucket=cfg.s3_bucket, CreateBucketConfiguration={"LocationConstraint": cfg.aws_region})


def payslip_pdf(name: str, period: str, gross: int, tax: int, net: int, currency: str) -> bytes:
    pdf = FPDF(format="A5")
    pdf.add_page()
    pdf.set_font("helvetica", "B", 14)
    pdf.cell(0, 10, f"Payslip {period}", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("helvetica", size=11)
    for label, value in (("Employee", name), ("Gross", gross), ("Income tax", tax), ("Net pay", net)):
        text = value if isinstance(value, str) else f"{currency} {value / 100:,.2f}"
        pdf.cell(40, 8, label)
        pdf.cell(0, 8, text, new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())


async def put_pdf(key: str, body: bytes) -> None:
    await asyncio.to_thread(
        s3().put_object, Bucket=settings().s3_bucket, Key=key, Body=body, ContentType="application/pdf"
    )
