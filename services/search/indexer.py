"""Consumes `payroll.run.completed` (employees) and `invoice.issued` (invoices) into Elasticsearch."""

import asyncio
import logging

from elasticsearch import AsyncElasticsearch
from elasticsearch.helpers import async_bulk

from common import kafka
from common.logs import log
from search.index import EMPLOYEES, INVOICES, invoice_doc

logger = logging.getLogger("search.indexer")


async def handle(es: AsyncElasticsearch, topic: str, event: dict) -> None:
    if topic == kafka.INVOICE_ISSUED:
        await es.index(index=INVOICES, id=event["invoice_id"], document=invoice_doc(event), refresh="wait_for")
        log(
            logger,
            "invoice indexed",
            invoice_id=event["invoice_id"],
            run_id=event["run_id"],
            cost_centre=event["cost_centre"],
        )
    elif topic == kafka.RUN_COMPLETED:
        actions = [
            {
                "_index": EMPLOYEES,
                "_id": e["id"],
                "_source": {
                    "name": e["name"],
                    "country": e["country"],
                    "cost_centre": e["cost_centre"],
                    "currency": e["currency"],
                    "last_run_id": event["run_id"],
                    "last_net_minor": e["net_minor"],
                },
            }
            for e in event["employees"]
        ]
        await async_bulk(es, actions, refresh="wait_for")
        log(logger, "employees indexed", run_id=event["run_id"], employees=len(actions))


async def consume_forever(es: AsyncElasticsearch, stop: asyncio.Event) -> None:
    while not stop.is_set():
        consumer = kafka.consumer("search-indexer", kafka.RUN_COMPLETED, kafka.INVOICE_ISSUED)
        try:
            await consumer.start()
            async for msg in consumer:
                await handle(es, msg.topic, msg.value)
                await consumer.commit()
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("indexer loop failed; retrying in 3s")
            await asyncio.sleep(3)
        finally:
            await consumer.stop()
