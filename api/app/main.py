"""FastAPI application and route handlers for transfers."""

import os
from contextlib import asynccontextmanager
from decimal import Decimal
from typing import Any
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from psycopg_pool import ConnectionPool
from psycopg.errors import ForeignKeyViolation

from app.db import create_pool, get_pool
from app.fees import calculate_fee
from app.repository import (
    cancel_pending_transfer,
    customer_exists,
    get_transfer as find_transfer,
    insert_transfer,
    list_customer_recipients,
    list_customer_transfers,
    list_customers,
    recipient_customer_id,
)
from app.schemas import TransferCreate, TransferResponse


def create_app(
    database_url: str | None = None,
    web_origin: str | None = None,
) -> FastAPI:
    """Create an app with its own pool, useful for runtime and integration tests."""
    pool = create_pool(database_url)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.pool = pool
        pool.open(wait=False)
        try:
            yield
        finally:
            pool.close()

    app = FastAPI(title="Wiremit Transfers API", lifespan=lifespan)
    origin = web_origin if web_origin is not None else os.environ.get("WEB_ORIGIN")
    if origin:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=[origin],
            allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
            allow_headers=["Content-Type"],
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request, error: RequestValidationError
    ) -> JSONResponse:
        # FastAPI normally returns 422; this API uses 400 for malformed input.
        first_error = error.errors()[0] if error.errors() else {}
        location = ".".join(str(part) for part in first_error.get("loc", ()) if part != "body")
        message = first_error.get("msg", "invalid request")
        detail = f"Invalid {location}: {message}" if location else f"Invalid request: {message}"
        return JSONResponse(status_code=400, content={"error": detail})

    @app.exception_handler(HTTPException)
    async def http_error_handler(request: Request, error: HTTPException) -> JSONResponse:
        detail = error.detail if isinstance(error.detail, str) else "Request failed"
        return JSONResponse(status_code=error.status_code, content={"error": detail})

    @app.get("/health")
    def health(pool: ConnectionPool = Depends(get_pool)) -> dict[str, str]:
        try:
            with pool.connection() as connection:
                connection.execute("SELECT 1")
        except Exception as error:
            raise HTTPException(status_code=503, detail="Database is unavailable") from error
        return {"status": "ok"}

    @app.post("/transfers", response_model=TransferResponse, status_code=201)
    def create_transfer(
        request: TransferCreate,
        pool: ConnectionPool = Depends(get_pool),
    ) -> TransferResponse:
        if not customer_exists(pool, request.customer_id):
            raise HTTPException(status_code=400, detail="Customer does not exist")

        owner_id = recipient_customer_id(pool, request.recipient_id)
        if owner_id is None:
            raise HTTPException(status_code=400, detail="Recipient does not exist")
        if owner_id != request.customer_id:
            raise HTTPException(
                status_code=400,
                detail="Recipient does not belong to this customer",
            )

        # Amount range checks happen at the API boundary, not in fee arithmetic.
        amount = request.amount
        fee = calculate_fee(amount)
        total = (amount + fee).quantize(Decimal("0.01"))
        try:
            row = insert_transfer(
                pool,
                request.customer_id,
                request.recipient_id,
                amount,
                fee,
                total,
            )
        except ForeignKeyViolation as error:
            # The database remains the last defence if ownership changes after our checks.
            raise HTTPException(
                status_code=400,
                detail="Customer or recipient is no longer available",
            ) from error
        return TransferResponse.from_row(row)

    @app.get("/transfers/{transfer_id}", response_model=TransferResponse)
    def read_transfer(
        transfer_id: int,
        pool: ConnectionPool = Depends(get_pool),
    ) -> TransferResponse:
        row = find_transfer(pool, transfer_id)
        if row is None:
            raise HTTPException(status_code=404, detail="Transfer not found")
        return TransferResponse.from_row(row)

    @app.patch("/transfers/{transfer_id}/cancel", response_model=TransferResponse)
    def cancel_transfer(
        transfer_id: int,
        pool: ConnectionPool = Depends(get_pool),
    ) -> TransferResponse:
        row = cancel_pending_transfer(pool, transfer_id)
        if row is not None:
            return TransferResponse.from_row(row)

        existing = find_transfer(pool, transfer_id)
        if existing is None:
            raise HTTPException(status_code=404, detail="Transfer not found")
        raise HTTPException(
            status_code=409,
            detail="Only a PENDING transfer can be cancelled",
        )

    @app.get("/customers/{customer_id}/transfers", response_model=list[TransferResponse])
    def read_customer_transfers(
        customer_id: int,
        status: str | None = None,
        pool: ConnectionPool = Depends(get_pool),
    ) -> list[TransferResponse]:
        if not customer_exists(pool, customer_id):
            raise HTTPException(status_code=404, detail="Customer not found")
        normalized_status = None
        if status is not None:
            normalized_status = status.upper()
            if normalized_status not in {"PENDING", "PAID", "FAILED", "CANCELLED"}:
                raise HTTPException(status_code=400, detail="Invalid transfer status")
        rows = list_customer_transfers(pool, customer_id, normalized_status)
        return [TransferResponse.from_row(row) for row in rows]

    @app.get("/customers")
    def read_customers(pool: ConnectionPool = Depends(get_pool)) -> list[dict[str, Any]]:
        return list_customers(pool)

    @app.get("/customers/{customer_id}/recipients")
    def read_customer_recipients(
        customer_id: int,
        pool: ConnectionPool = Depends(get_pool),
    ) -> list[dict[str, Any]]:
        if not customer_exists(pool, customer_id):
            raise HTTPException(status_code=404, detail="Customer not found")
        return list_customer_recipients(pool, customer_id)

    return app


app = create_app()
