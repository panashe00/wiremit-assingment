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


def get_transfer(pool: ConnectionPool, transfer_id: int) -> dict[str, Any] | None:
    """Find one transfer by its ID."""
    with pool.connection() as connection:
        cursor = connection.cursor(row_factory=dict_row)
        return cursor.execute(
            """SELECT id, customer_id, recipient_id, amount, fee, total, status, created_at
               FROM transfers WHERE id = %s""",
            (transfer_id,),
        ).fetchone()


def cancel_pending_transfer(
    pool: ConnectionPool, transfer_id: int
) -> dict[str, Any] | None:
    """Atomically cancel only a pending transfer and return the updated row."""
    query = """
        UPDATE transfers
        SET status = 'CANCELLED'
        WHERE id = %s AND status = 'PENDING'
        RETURNING id, customer_id, recipient_id, amount, fee, total, status, created_at
    """
    with pool.connection() as connection:
        cursor = connection.cursor(row_factory=dict_row)
        return cursor.execute(query, (transfer_id,)).fetchone()


def list_customer_transfers(
    pool: ConnectionPool, customer_id: int, status: str | None = None
) -> list[dict[str, Any]]:
    """Return a customer's transfers newest first, optionally by a fixed status."""
    if status is None:
        query = """
            SELECT id, customer_id, recipient_id, amount, fee, total, status, created_at
            FROM transfers
            WHERE customer_id = %s
            ORDER BY created_at DESC, id DESC
        """
        parameters = (customer_id,)
    else:
        # Keep status in a value parameter; the query shape is selected in code.
        query = """
            SELECT id, customer_id, recipient_id, amount, fee, total, status, created_at
            FROM transfers
            WHERE customer_id = %s AND status = %s
            ORDER BY created_at DESC, id DESC
        """
        parameters = (customer_id, status)

    with pool.connection() as connection:
        cursor = connection.cursor(row_factory=dict_row)
        return cursor.execute(query, parameters).fetchall()


def list_customers(pool: ConnectionPool) -> list[dict[str, Any]]:
    """Return customers in stable ID order for the web form."""
    with pool.connection() as connection:
        cursor = connection.cursor(row_factory=dict_row)
        return cursor.execute(
            "SELECT id, name, email FROM customers ORDER BY id"
        ).fetchall()


def list_customer_recipients(
    pool: ConnectionPool, customer_id: int
) -> list[dict[str, Any]]:
    """Return only recipients owned by the requested customer."""
    with pool.connection() as connection:
        cursor = connection.cursor(row_factory=dict_row)
        return cursor.execute(
            "SELECT id, name FROM recipients WHERE customer_id = %s ORDER BY id",
            (customer_id,),
        ).fetchall()
