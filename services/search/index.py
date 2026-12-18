"""Elasticsearch indexes (the NoSQL store) and the queries behind GET /search."""

from elasticsearch import AsyncElasticsearch

INVOICES = "invoices"
EMPLOYEES = "employees"

MAPPINGS = {
    INVOICES: {
        "properties": {
            "invoice_id": {"type": "keyword"},
            "run_id": {"type": "keyword"},
            "period": {"type": "keyword"},
            "cost_centre": {"type": "text", "fields": {"raw": {"type": "keyword"}}},
            "currency": {"type": "keyword"},
            "total_minor": {"type": "long"},
            "categories": {"type": "keyword"},
            "search_text": {"type": "text", "analyzer": "english"},
            "lines": {
                "type": "nested",
                "properties": {
                    "text": {"type": "text", "analyzer": "english"},
                    "amount_minor": {"type": "long"},
                    "category": {"type": "keyword"},
                    "source": {"type": "keyword"},
                },
            },
        }
    },
    EMPLOYEES: {
        "properties": {
            "name": {"type": "text", "fields": {"raw": {"type": "keyword"}}},
            "country": {"type": "keyword"},
            "cost_centre": {"type": "keyword"},
            "currency": {"type": "keyword"},
            "last_run_id": {"type": "keyword"},
            "last_net_minor": {"type": "long"},
        }
    },
}


async def ensure_indexes(es: AsyncElasticsearch) -> None:
    for name, mappings in MAPPINGS.items():
        if not await es.indices.exists(index=name):
            await es.indices.create(index=name, mappings=mappings, settings={"number_of_replicas": 0})


def invoice_doc(event: dict) -> dict:
    lines = event["lines"]
    return {
        "invoice_id": event["invoice_id"],
        "run_id": event["run_id"],
        "period": event["period"],
        "cost_centre": event["cost_centre"],
        "currency": event["currency"],
        "total_minor": event["total_minor"],
        "categories": sorted({ln["category"] for ln in lines}),
        "search_text": " ".join([event["cost_centre"], *(ln["text"] for ln in lines)]),
        "lines": lines,
    }


def invoice_query(q: str | None, category: str | None, run_id: str | None) -> dict:
    must = [{"multi_match": {"query": q, "fields": ["cost_centre^3", "search_text"]}}] if q else [{"match_all": {}}]
    filters = []
    if category:
        filters.append({"term": {"categories": category}})
    if run_id:
        filters.append({"term": {"run_id": run_id}})
    return {"bool": {"must": must, "filter": filters}}


async def search_invoices(
    es: AsyncElasticsearch, q: str | None, category: str | None, run_id: str | None, size: int = 20
) -> dict:
    resp = await es.search(
        index=INVOICES,
        query=invoice_query(q, category, run_id),
        aggs={"category": {"terms": {"field": "categories", "size": 10}}},
        highlight={"encoder": "html", "fields": {"search_text": {}}},
        size=size,
        sort=["_score", {"cost_centre.raw": "asc"}],
    )
    hits = [
        {**h["_source"], "score": h["_score"], "highlight": h.get("highlight", {}).get("search_text", [])}
        for h in resp["hits"]["hits"]
    ]
    facets = [{"key": b["key"], "count": b["doc_count"]} for b in resp["aggregations"]["category"]["buckets"]]
    return {"total": resp["hits"]["total"]["value"], "hits": hits, "facets": {"category": facets}}
