import uuid

import psycopg
import pytest

from metric_agent import store
from metric_agent.config import get_settings

DIMENSIONS = 3


@pytest.fixture
def state_url():
    url = get_settings().state_database_url
    if url is None:
        pytest.skip("STATE_DATABASE_URL is not set")
    return url


@pytest.fixture
def conn(state_url):
    """A connection whose tables live in a throwaway schema, dropped after the test."""
    schema = f"test_{uuid.uuid4().hex[:12]}"
    with psycopg.connect(state_url, autocommit=True) as admin:
        admin.execute(f"CREATE SCHEMA {schema}")
    try:
        with store.connect(state_url, schema) as connection:
            store.create_schema(connection, dimensions=DIMENSIONS)
            yield connection
    finally:
        with psycopg.connect(state_url, autocommit=True) as admin:
            admin.execute(f"DROP SCHEMA {schema} CASCADE")
