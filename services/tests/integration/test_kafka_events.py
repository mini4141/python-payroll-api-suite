"""Kafka (Testcontainers): topics exist and a JSON event round-trips through a consumer group."""

import asyncio

import pytest

pytestmark = pytest.mark.integration


async def test_invoice_issued_round_trip(kafka):
    from common import kafka as k

    await k.ensure_topics()
    producer = k.producer()
    await producer.start()
    try:
        await producer.send_and_wait(k.INVOICE_ISSUED, {"invoice_id": "inv-1", "run_id": "run-1"}, key="run-1")
    finally:
        await producer.stop()
    consumer = k.consumer("it-test", k.INVOICE_ISSUED)
    await consumer.start()
    try:
        msg = await asyncio.wait_for(consumer.getone(), timeout=30)
    finally:
        await consumer.stop()
    assert msg.key == b"run-1" and msg.value == {"invoice_id": "inv-1", "run_id": "run-1"}
