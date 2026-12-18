"""Testcontainers: one container per store for the whole session; settings point at them."""

import os

import pytest
from testcontainers.community.elasticsearch import ElasticSearchContainer
from testcontainers.community.kafka import KafkaContainer
from testcontainers.community.postgres import PostgresContainer
from testcontainers.community.redis import RedisContainer

from common.config import settings

pytestmark = pytest.mark.integration


def _reset():
    import bff.clients as clients
    import common.db as db

    settings.cache_clear()
    db._engine = db._sessions = None
    clients._redis = None


@pytest.fixture(scope="session")
def postgres():
    with PostgresContainer(
        "postgres:16.11", username="payroll", password="payroll", dbname="payroll", driver="asyncpg"
    ) as pg:
        os.environ["DATABASE_URL"] = pg.get_connection_url()
        _reset()
        from alembic import command
        from alembic.config import Config

        command.upgrade(Config(os.path.join(os.path.dirname(__file__), "..", "..", "alembic.ini")), "head")
        yield pg


@pytest.fixture(scope="session")
def kafka():
    with KafkaContainer("confluentinc/cp-kafka:7.9.1").with_kraft() as k:
        os.environ["KAFKA_BOOTSTRAP"] = k.get_bootstrap_server()
        _reset()
        yield k


@pytest.fixture(scope="session")
def elasticsearch():
    with ElasticSearchContainer("docker.elastic.co/elasticsearch/elasticsearch:8.19.26", mem_limit="1g") as es:
        os.environ["ES_URL"] = f"http://{es.get_container_host_ip()}:{es.get_exposed_port(9200)}"
        _reset()
        yield es


@pytest.fixture(scope="session")
def redis_container():
    with RedisContainer("redis:7.4.12-alpine") as r:
        os.environ["REDIS_URL"] = f"redis://{r.get_container_host_ip()}:{r.get_exposed_port(6379)}/0"
        _reset()
        yield r
