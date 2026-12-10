from fastapi.testclient import TestClient
from psycopg.conninfo import conninfo_to_dict

from app.db import database_connection_info
from app.main import create_app


def test_health_runs_select_one_and_returns_ok(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_database_url_takes_precedence_over_postgres_parts(monkeypatch) -> None:
    monkeypatch.setenv(
        "DATABASE_URL", "postgresql://url_user:url_pass@db.example:5432/url_db"
    )
    monkeypatch.setenv("POSTGRES_HOST", "parts.example")

    connection_info = conninfo_to_dict(database_connection_info())

    assert connection_info["host"] == "db.example"
    assert connection_info["dbname"] == "url_db"


def test_health_returns_503_when_database_is_unreachable() -> None:
    app = create_app(database_url="postgresql://invalid:invalid@127.0.0.1:1/wiremit")

    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 503
    assert response.json()["error"]


def test_cors_allows_only_the_configured_origin(client: TestClient) -> None:
    allowed = client.options(
        "/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    denied = client.options(
        "/health",
        headers={
            "Origin": "http://localhost:9999",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:5173"
    assert denied.headers.get("access-control-allow-origin") is None


def post_transfer(client: TestClient, amount: object = "100.00", **overrides: object):
    payload = {"customerId": 1, "recipientId": 1, "amount": amount}
    payload.update(overrides)
    return client.post("/transfers", json=payload)


def test_create_transfer_calculates_fee_and_returns_201(client: TestClient) -> None:
    response = post_transfer(client, "100.00")

    assert response.status_code == 201
    assert response.json()["status"] == "PENDING"
    assert response.json()["amount"] == "100.00"
    assert response.json()["fee"] == "3.00"
    assert response.json()["total"] == "103.00"
    assert response.json()["customerId"] == 1
    assert response.json()["recipientId"] == 1
    assert response.json()["createdAt"].endswith("Z")


def test_create_transfer_accepts_minimum_and_maximum_amounts(client: TestClient) -> None:
    minimum = post_transfer(client, "10.00")
    maximum = post_transfer(client, "1000.00")

    assert (minimum.status_code, minimum.json()["fee"], minimum.json()["total"]) == (
        201,
        "2.00",
        "12.00",
    )
    assert (maximum.status_code, maximum.json()["fee"], maximum.json()["total"]) == (
        201,
        "30.00",
        "1030.00",
    )


def test_create_transfer_accepts_json_number_and_rounds_half_up(client: TestClient) -> None:
    response = post_transfer(client, 100.50)

    assert response.status_code == 201
    assert response.json()["fee"] == "3.02"
    assert response.json()["total"] == "103.52"


def test_create_transfer_rejects_invalid_amounts(client: TestClient) -> None:
    for amount in (9.99, 1000.01, 0, -1, "abc", "NaN", "Infinity", "10.000", True):
        response = post_transfer(client, amount)
        assert response.status_code == 400, f"amount {amount!r} should be rejected"
        assert response.json().get("error")


def test_create_transfer_rejects_missing_fields_and_wrong_types(client: TestClient) -> None:
    for payload in (
        {"recipientId": 1, "amount": "10.00"},
        {"customerId": 1, "amount": "10.00"},
        {"customerId": 1, "recipientId": 1},
        {"customerId": "1", "recipientId": 1, "amount": "10.00"},
        {"customerId": 1, "recipientId": True, "amount": "10.00"},
        {"customerId": 1, "recipientId": 1, "amount": []},
    ):
        response = client.post("/transfers", json=payload)
        assert response.status_code == 400
        assert response.json().get("error")


def test_create_transfer_rejects_unknown_customer(client: TestClient) -> None:
    response = post_transfer(client, "10.00", customerId=99999)

    assert response.status_code == 400
    assert "customer" in response.json()["error"].lower()


def test_create_transfer_rejects_unknown_recipient(client: TestClient) -> None:
    response = post_transfer(client, "10.00", recipientId=99999)

    assert response.status_code == 400
    assert "recipient" in response.json()["error"].lower()
    assert "belong" not in response.json()["error"].lower()


def test_create_transfer_rejects_recipient_owned_by_another_customer(
    client: TestClient,
) -> None:
    response = post_transfer(client, "10.00", customerId=2, recipientId=1)

    assert response.status_code == 400
    assert "belong" in response.json()["error"].lower()


def test_get_transfer_returns_transfer_or_404(client: TestClient) -> None:
    found = client.get("/transfers/1")
    missing = client.get("/transfers/99999")

    assert found.status_code == 200
    assert found.json()["id"] == 1
    assert found.json()["customerId"] == 1
    assert found.json()["amount"] == "10.00"
    assert missing.status_code == 404
    assert "transfer" in missing.json()["error"].lower()


def test_malformed_transfer_id_returns_400(client: TestClient) -> None:
    response = client.get("/transfers/abc")

    assert response.status_code == 400
    assert response.json().get("error")


def test_cancel_pending_transfer_is_atomic_and_returns_cancelled(client: TestClient) -> None:
    response = client.patch("/transfers/1/cancel")
    again = client.patch("/transfers/1/cancel")

    assert response.status_code == 200
    assert response.json()["status"] == "CANCELLED"
    assert again.status_code == 409


def test_cancel_paid_transfer_returns_conflict(client: TestClient) -> None:
    response = client.patch("/transfers/3/cancel")

    assert response.status_code == 409
    assert "pending" in response.json()["error"].lower()


def test_cancel_unknown_transfer_returns_404(client: TestClient) -> None:
    response = client.patch("/transfers/99999/cancel")

    assert response.status_code == 404


def test_customer_transfer_list_is_newest_first(client: TestClient) -> None:
    response = client.get("/customers/1/transfers")
    transfers = response.json()

    assert response.status_code == 200
    assert [transfer["createdAt"] for transfer in transfers] == sorted(
        (transfer["createdAt"] for transfer in transfers), reverse=True
    )
    assert [transfer["id"] for transfer in transfers[:3]] == [1, 12, 2]


def test_customer_transfer_list_filters_status_case_insensitively(
    client: TestClient,
) -> None:
    response = client.get("/customers/1/transfers?status=paid")

    assert response.status_code == 200
    assert response.json()
    assert {transfer["status"] for transfer in response.json()} == {"PAID"}


def test_customer_transfer_list_rejects_invalid_status_safely(client: TestClient) -> None:
    for status in ("UNKNOWN", "PENDING' OR 1=1 --"):
        response = client.get("/customers/1/transfers", params={"status": status})
        assert response.status_code == 400
        assert response.json().get("error")


def test_customer_transfer_list_unknown_customer_returns_404(client: TestClient) -> None:
    response = client.get("/customers/99999/transfers")

    assert response.status_code == 404


def test_list_customers(client: TestClient) -> None:
    response = client.get("/customers")

    assert response.status_code == 200
    assert len(response.json()) == 4
    assert response.json()[0]["name"] == "Tariro Moyo"


def test_list_customer_recipients_and_unknown_customer(client: TestClient) -> None:
    recipients = client.get("/customers/1/recipients")
    missing = client.get("/customers/99999/recipients")

    assert recipients.status_code == 200
    assert [recipient["name"] for recipient in recipients.json()] == [
        "Nyasha Moyo",
        "Tendai Moyo",
    ]
    assert missing.status_code == 404


def test_malformed_json_returns_400(client: TestClient) -> None:
    response = client.post(
        "/transfers",
        content='{"customerId": 1, "recipientId": 1,',
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 400
    assert response.json().get("error")
