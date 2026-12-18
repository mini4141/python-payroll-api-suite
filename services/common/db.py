"""SQLAlchemy 2 models (one PostgreSQL database; Alembic owns the schema)."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from common.config import settings


def utcnow() -> datetime:
    return datetime.now(UTC)


def new_id() -> str:
    return str(uuid.uuid4())


class Base(DeclarativeBase):
    pass


class CountryRate(Base):
    __tablename__ = "country_rates"
    country: Mapped[str] = mapped_column(String(2), primary_key=True)
    tax_rate_bp: Mapped[int] = mapped_column(Integer)  # flat income tax, basis points
    employer_rate_bp: Mapped[int] = mapped_column(Integer)  # flat employer social contribution, basis points


class Employee(Base):
    __tablename__ = "employees"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(120))
    country: Mapped[str] = mapped_column(ForeignKey("country_rates.country"))
    cost_centre: Mapped[str] = mapped_column(String(60), index=True)
    salary_minor: Mapped[int] = mapped_column(BigInteger)  # monthly gross
    currency: Mapped[str] = mapped_column(String(3))


class PayrollRun(Base):
    __tablename__ = "payroll_runs"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    period: Mapped[str] = mapped_column(String(7))
    status: Mapped[str] = mapped_column(String(20))  # running | completed | invoiced | failed
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    invoiced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    payslips: Mapped[list["Payslip"]] = relationship(back_populates="run")


class Payslip(Base):
    __tablename__ = "payslips"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    run_id: Mapped[str] = mapped_column(ForeignKey("payroll_runs.id"), index=True)
    employee_id: Mapped[str] = mapped_column(ForeignKey("employees.id"))
    gross_minor: Mapped[int] = mapped_column(BigInteger)
    tax_minor: Mapped[int] = mapped_column(BigInteger)
    net_minor: Mapped[int] = mapped_column(BigInteger)
    employer_minor: Mapped[int] = mapped_column(BigInteger)
    currency: Mapped[str] = mapped_column(String(3))
    pdf_key: Mapped[str] = mapped_column(String(200))
    run: Mapped[PayrollRun] = relationship(back_populates="payslips")


class Invoice(Base):
    __tablename__ = "invoices"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    run_id: Mapped[str] = mapped_column(String(36), index=True)
    period: Mapped[str] = mapped_column(String(7))
    cost_centre: Mapped[str] = mapped_column(String(60))
    total_minor: Mapped[int] = mapped_column(BigInteger)
    currency: Mapped[str] = mapped_column(String(3))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    lines: Mapped[list["InvoiceLine"]] = relationship(back_populates="invoice", order_by="InvoiceLine.position")


class InvoiceLine(Base):
    __tablename__ = "invoice_lines"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    invoice_id: Mapped[str] = mapped_column(ForeignKey("invoices.id"), index=True)
    position: Mapped[int] = mapped_column(Integer)
    text: Mapped[str] = mapped_column(String(300))
    amount_minor: Mapped[int] = mapped_column(BigInteger)
    category: Mapped[str] = mapped_column(String(20))
    source: Mapped[str] = mapped_column(String(10))  # llm | fallback
    invoice: Mapped[Invoice] = relationship(back_populates="lines")


class CtaClick(Base):
    __tablename__ = "cta_clicks"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    variant: Mapped[str] = mapped_column(String(1))
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


_engine = None
_sessions: async_sessionmaker[AsyncSession] | None = None


def sessions() -> async_sessionmaker[AsyncSession]:
    global _engine, _sessions
    if _sessions is None:
        _engine = create_async_engine(settings().database_url, pool_size=10, pool_pre_ping=True)
        _sessions = async_sessionmaker(_engine, expire_on_commit=False)
    return _sessions
