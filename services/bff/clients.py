"""Downstream REST calls with the caller's JWT, and the Redis cache and rate limiter."""

import json
import logging
import time

import httpx
from redis.asyncio import Redis

from common.config import settings
from common.logs import log

logger = logging.getLogger("bff")
_redis: Redis | None = None
_http: httpx.AsyncClient | None = None


def redis() -> Redis:
    global _redis
    _redis = _redis or Redis.from_url(settings().redis_url, decode_responses=True)
    return _redis


def http() -> httpx.AsyncClient:
    global _http
    _http = _http or httpx.AsyncClient(timeout=60)
    return _http


async def get_json(url: str, token: str, **params) -> dict | list:
    resp = await http().get(url, params={k: v for k, v in params.items() if v}, headers={"authorization": token})
    resp.raise_for_status()
    return resp.json()


async def post_json(url: str, token: str, body: dict) -> dict:
    resp = await http().post(url, json=body, headers={"authorization": token})
    resp.raise_for_status()
    return resp.json()


async def run_with_invoices(run_id: str, token: str) -> dict:
    """Run summary plus its invoices; cached in Redis (short while running, longer once invoiced)."""
    key = f"run-summary:{run_id}"
    cached = await redis().get(key)
    if cached:
        log(logger, "run summary cache hit", run_id=run_id)
        return json.loads(cached)
    cfg = settings()
    run = await get_json(f"{cfg.payroll_url}/payroll/runs/{run_id}", token)
    run["invoices"] = await get_json(f"{cfg.invoicing_url}/invoices", token, run_id=run_id)
    ttl = 300 if run["status"] == "invoiced" else 1
    await redis().set(key, json.dumps(run), ex=ttl)
    log(logger, "run summary cache miss", run_id=run_id, status=run["status"], ttl=ttl)
    return run


async def allow(bucket: str, ident: str, limit: int) -> bool:
    """Fixed-window rate limit: `limit` calls per minute per (bucket, ident)."""
    key = f"rl:{bucket}:{ident}:{int(time.time() // 60)}"
    pipe = redis().pipeline()
    pipe.incr(key)
    pipe.expire(key, 70)
    count, _ = await pipe.execute()
    return count <= limit
