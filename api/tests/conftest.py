"""Real-PostgreSQL fixtures shared by API integration tests."""

import os
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient

from app.main import create_app


ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def reset_database() -> None:
    """Reload schema and demo seed before each test for deterministic data."""
    database_url = os.environ.get("TEST_DATABASE_URL")
    if not database_url:
        pytest.fail("Set TEST_DATABASE_URL to a disposable PostgreSQL database")

    with psycopg.connect(database_url, autocommit=True) as connection:
        connection.execute((ROOT / "db" / "schema.sql").read_text())
        connection.execute((ROOT / "db" / "seed.sql").read_text())


@pytest.fixture
def client(reset_database: None) -> TestClient:
    """Start the API against the isolated real test database."""
    database_url = os.environ["TEST_DATABASE_URL"]
    with TestClient(
        create_app(database_url=database_url, web_origin="http://localhost:5173")
    ) as test_client:
        yield test_client
