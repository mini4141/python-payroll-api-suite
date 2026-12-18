"""Redis (Testcontainers): the BFF rate limiter and run-summary cache."""

import pytest

pytestmark = pytest.mark.integration


async def test_rate_limit_and_cache(redis_container):
    from bff import clients

    results = [await clients.allow("login", "10.0.0.1", 3) for _ in range(5)]
    assert results == [True, True, True, False, False]
    await clients.redis().set("run-summary:x", '{"status": "invoiced"}', ex=5)
    assert await clients.redis().get("run-summary:x") == '{"status": "invoiced"}'
