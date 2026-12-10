"""PostgreSQL connection pool setup for the API."""

import os
from collections.abc import Iterator

from fastapi import Request
from psycopg.conninfo import make_conninfo
from psycopg_pool import ConnectionPool


def database_connection_info(database_url: str | None = None) -> str:
    """Use DATABASE_URL, or compose connection info from POSTGRES_* settings."""
    database_url = database_url or os.environ.get("DATABASE_URL")
    if database_url:
        return database_url

    # libpq can read unset options from its normal environment/configuration.
    options = {
        "host": os.environ.get("POSTGRES_HOST"),
        "port": os.environ.get("POSTGRES_PORT"),
        "user": os.environ.get("POSTGRES_USER"),
        "password": os.environ.get("POSTGRES_PASSWORD"),
        "dbname": os.environ.get("POSTGRES_DB"),
    }
    return make_conninfo(**{key: value for key, value in options.items() if value is not None})


def create_pool(database_url: str | None = None) -> ConnectionPool:
    """Build a pool that is opened and closed by the FastAPI lifespan."""
    return ConnectionPool(
        conninfo=database_connection_info(database_url),
        min_size=1,
        max_size=10,
        timeout=2,
        open=False,
    )


def get_pool(request: Request) -> ConnectionPool:
    """Return the pool owned by this app instance."""
    return request.app.state.pool


def get_connection(request: Request) -> Iterator:
    """Provide a pooled connection to a synchronous route."""
    with get_pool(request).connection() as connection:
        yield connection
