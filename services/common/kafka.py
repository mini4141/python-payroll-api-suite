"""Kafka topics and JSON producer/consumer helpers (aiokafka)."""

import json

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from aiokafka.admin import AIOKafkaAdminClient, NewTopic
from aiokafka.errors import TopicAlreadyExistsError

from common.config import settings

RUN_COMPLETED = "payroll.run.completed"
INVOICE_ISSUED = "invoice.issued"
TOPICS = [RUN_COMPLETED, INVOICE_ISSUED]


def producer() -> AIOKafkaProducer:
    return AIOKafkaProducer(
        bootstrap_servers=settings().kafka_bootstrap,
        value_serializer=lambda v: json.dumps(v).encode(),
        key_serializer=lambda k: k.encode() if k else None,
        acks="all",
        enable_idempotence=True,
    )


def consumer(group: str, *topics: str) -> AIOKafkaConsumer:
    return AIOKafkaConsumer(
        *topics,
        bootstrap_servers=settings().kafka_bootstrap,
        group_id=group,
        value_deserializer=lambda v: json.loads(v.decode()),
        auto_offset_reset="earliest",
        enable_auto_commit=False,
    )


async def ensure_topics() -> None:
    admin = AIOKafkaAdminClient(bootstrap_servers=settings().kafka_bootstrap)
    await admin.start()
    try:
        existing = set(await admin.list_topics())
        missing = [NewTopic(t, num_partitions=3, replication_factor=1) for t in TOPICS if t not in existing]
        if missing:
            try:
                await admin.create_topics(missing)
            except TopicAlreadyExistsError:
                pass
    finally:
        await admin.close()
