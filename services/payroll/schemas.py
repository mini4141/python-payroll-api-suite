from datetime import datetime

from pydantic import BaseModel, Field


class RunRequest(BaseModel):
    period: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$", examples=["2026-12"])


class Totals(BaseModel):
    currency: str
    gross_minor: int
    tax_minor: int
    net_minor: int
    employer_minor: int


class RunOut(BaseModel):
    id: str
    period: str
    status: str
    payslips: int
    totals: Totals | None
    created_at: datetime
    completed_at: datetime | None
    invoiced_at: datetime | None


class PayslipOut(BaseModel):
    id: str
    employee: str
    country: str
    cost_centre: str
    gross_minor: int
    tax_minor: int
    net_minor: int
    currency: str
    pdf_key: str
