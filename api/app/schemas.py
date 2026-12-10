"""Request and response shapes at the HTTP boundary."""

from datetime import datetime, timezone
from decimal import Decimal, DecimalException
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, StrictInt, field_validator

from app.fees import CENT


class TransferCreate(BaseModel):
    """A transfer request using the camelCase names in the API contract."""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    customer_id: StrictInt = Field(alias="customerId")
    recipient_id: StrictInt = Field(alias="recipientId")
    amount: Decimal

    @field_validator("amount", mode="before")
    @classmethod
    def parse_amount(cls, value: Any) -> Decimal:
        """Accept JSON numbers or strings, but never bools or excess precision."""
        if isinstance(value, bool) or not isinstance(value, (Decimal, int, float, str)):
            raise ValueError("amount must be a number or numeric string")
        try:
            # Decimal(str(...)) avoids carrying a JSON float's binary approximation.
            amount = Decimal(str(value))
        except (DecimalException, TypeError, ValueError) as error:
            raise ValueError("amount must be a valid number") from error

        if not amount.is_finite():
            raise ValueError("amount must be finite")
        if amount.as_tuple().exponent < -2:
            raise ValueError("amount must have no more than 2 decimal places")
        if amount < Decimal("10.00") or amount > Decimal("1000.00"):
            raise ValueError("amount must be between 10.00 and 1000.00")
        try:
            return amount.quantize(CENT)
        except DecimalException as error:
            raise ValueError("amount cannot be represented to cents") from error


class TransferResponse(BaseModel):
    """A transfer response with money formatted as two-place strings."""

    model_config = ConfigDict(populate_by_name=True)

    id: int
    customer_id: int = Field(alias="customerId")
    recipient_id: int = Field(alias="recipientId")
    amount: str
    fee: str
    total: str
    status: str
    created_at: str = Field(alias="createdAt")

    @classmethod
    def from_row(cls, row: dict[str, Any]) -> "TransferResponse":
        """Convert a PostgreSQL row to the public JSON representation."""
        created_at: datetime = row["created_at"]
        return cls(
            id=row["id"],
            customer_id=row["customer_id"],
            recipient_id=row["recipient_id"],
            amount=f'{Decimal(row["amount"]):.2f}',
            fee=f'{Decimal(row["fee"]):.2f}',
            total=f'{Decimal(row["total"]):.2f}',
            status=row["status"],
            created_at=created_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
        )
