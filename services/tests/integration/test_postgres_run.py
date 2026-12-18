"""PostgreSQL (Testcontainers): a payroll run stores 50 payslips and emits one event."""

import pytest
from sqlalchemy import func, select

pytestmark = pytest.mark.integration


class FakeProducer:
    def __init__(self):
        self.sent = []

    async def send_and_wait(self, topic, value, key=None):
        self.sent.append((topic, value, key))


async def test_run_payroll_for_50_employees(postgres, monkeypatch):
    from common.db import Employee, Payslip, sessions
    from common.seed import seed
    from payroll import service

    monkeypatch.setattr("common.seed.kafka.ensure_topics", _noop)
    monkeypatch.setattr("common.seed.ensure_bucket", lambda: None)
    uploads = []
    monkeypatch.setattr(service, "put_pdf", lambda key, body: _record(uploads, key, body))
    await seed()

    producer = FakeProducer()
    run = await service.run_payroll("2026-12", producer)
    summary = await service.run_summary(run.id)

    async with sessions()() as db:
        assert (await db.execute(select(func.count(Employee.id)))).scalar_one() == 50
        assert (await db.execute(select(func.count(Payslip.id)).where(Payslip.run_id == run.id))).scalar_one() == 50
    assert summary["status"] == "completed" and summary["payslips"] == 50
    t = summary["totals"]
    assert t["gross_minor"] == t["tax_minor"] + t["net_minor"]
    assert len(uploads) == 50 and all(body.startswith(b"%PDF") for _, body in uploads)
    assert [(topic, key) for topic, _, key in producer.sent] == [("payroll.run.completed", run.id)]
    assert len(producer.sent[0][1]["employees"]) == 50


async def _noop():
    return None


async def _record(uploads, key, body):
    uploads.append((key, body))
