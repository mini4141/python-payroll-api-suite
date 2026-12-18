"""Elasticsearch (Testcontainers): indexed invoices are found by text, filtered and faceted by category."""

import pytest
from elasticsearch import AsyncElasticsearch

pytestmark = pytest.mark.integration


def _event(invoice_id, cc, texts_cats):
    return {
        "invoice_id": invoice_id,
        "run_id": "run-1",
        "period": "2026-12",
        "cost_centre": cc,
        "currency": "EUR",
        "total_minor": 1000,
        "lines": [{"text": t, "amount_minor": 250, "category": c, "source": "llm"} for t, c in texts_cats],
    }


async def test_text_query_returns_expected_invoice_first(elasticsearch):
    from common.config import settings
    from search.index import INVOICES, ensure_indexes, invoice_doc, search_invoices

    es = AsyncElasticsearch(settings().es_url)
    try:
        await ensure_indexes(es)
        for ev in (
            _event(
                "a",
                "Engineering",
                [("Gross salaries, Engineering team", "salaries"), ("Private health insurance top-up", "benefits")],
            ),
            _event("b", "Sales", [("Gross salaries, Sales team", "salaries"), ("Service fee", "fees")]),
        ):
            await es.index(index=INVOICES, id=ev["invoice_id"], document=invoice_doc(ev), refresh="wait_for")
        res = await search_invoices(es, "health insurance", None, None)
        assert res["hits"][0]["invoice_id"] == "a"
        assert {f["key"]: f["count"] for f in res["facets"]["category"]}["benefits"] == 1
        fees = await search_invoices(es, None, "fees", None)
        assert [h["invoice_id"] for h in fees["hits"]] == ["b"]
    finally:
        await es.close()
