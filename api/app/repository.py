"""Small parameterized SQL functions for transfer persistence."""

from decimal import Decimal
from typing import Any

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool


def customer_exists(pool: ConnectionPool, customer_id: int) -> bool:
    """Check whether a sender exists before attempting a transfer insert."""
    with pool.connection() as connection:
        row = connection.execute(
            "SELECT 1 FROM customers WHERE id = %s", (customer_id,)
        ).fetchone()
    return row is not None


def recipient_customer_id(pool: ConnectionPool, recipient_id: int) -> int | None:
    """Return the recipient owner, or None when the recipient does not exist."""
    with pool.connection() as connection:
        row = connection.execute(
            "SELECT customer_id FROM recipients WHERE id = %s", (recipient_id,)
        ).fetchone()
    return row[0] if row else None


def insert_transfer(
    pool: ConnectionPool,
    customer_id: int,
    recipient_id: int,
    amount: Decimal,
    fee: Decimal,
    total: Decimal,
) -> dict[str, Any]:
    """Insert a pending transfer and return its stored fields."""
    query = """
        INSERT INTO transfers (customer_id, recipient_id, amount, fee, total, status)
        VALUES (%s, %s, %s, %s, %s, 'PENDING')
        RETURNING id, customer_id, recipient_id, amount, fee, total, status, created_at
    """
    with pool.connection() as connection:
        cursor = connection.cursor(row_factory=dict_row)
        row = cursor.execute(
            query, (customer_id, recipient_id, amount, fee, total)
        ).fetchone()
    return row
