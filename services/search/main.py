"""search service: Elasticsearch-backed invoice and employee search (REST, OpenAPI)."""

import asyncio
from contextlib import asynccontextmanager

from elasticsearch import AsyncElasticsearch
from fastapi import Depends, FastAPI, Query

from common.auth import require_user
from common.config import settings
from common.health import router as health
from common.logs import setup
from search import indexer
from search.index import EMPLOYEES, ensure_indexes, search_invoices

logger = setup("search")
state: dict = {}


@asynccontextmanager
async def lifespan(_: FastAPI):
    es = AsyncElasticsearch(settings().es_url, request_timeout=30)
    for _attempt in range(60):
        try:
            await ensure_indexes(es)
            break
        except Exception:
            await asyncio.sleep(2)
    state["es"] = es
    stop = asyncio.Event()
    task = asyncio.create_task(indexer.consume_forever(es, stop))
    yield
    stop.set()
    task.cancel()
    await es.close()


app = FastAPI(
    title="search", version="1.0.0", description="Invoice and employee search on Elasticsearch.", lifespan=lifespan
)
app.include_router(health)


@app.get("/search", tags=["search"])
async def search(
    q: str | None = Query(default=None, description="free text"),
    category: str | None = Query(default=None, description="salaries | taxes | benefits | fees | other"),
    run_id: str | None = None,
    _user: dict = Depends(require_user),
) -> dict:
    return await search_invoices(state["es"], q, category, run_id)


@app.get("/search/employees", tags=["search"])
async def employees(q: str, _user: dict = Depends(require_user)) -> dict:
    resp = await state["es"].search(index=EMPLOYEES, query={"match": {"name": q}}, size=10)
    return {"total": resp["hits"]["total"]["value"], "hits": [h["_source"] for h in resp["hits"]["hits"]]}
