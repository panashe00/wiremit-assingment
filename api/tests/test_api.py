from fastapi.testclient import TestClient

from app.main import create_app


def test_health_runs_select_one_and_returns_ok(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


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
