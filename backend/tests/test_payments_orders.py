import hashlib
import hmac

import pytest
from fastapi.testclient import TestClient

from tests.conftest import auth

SECRET = "razorpay_test_secret"


def _sign(order_id: str, payment_id: str) -> str:
    return hmac.new(
        SECRET.encode(), f"{order_id}|{payment_id}".encode(), hashlib.sha256
    ).hexdigest()


@pytest.fixture(autouse=True)
def fake_razorpay(monkeypatch: pytest.MonkeyPatch) -> None:
    counter = {"n": 0}

    def fake_create_order(amount_paise: int, receipt: str, currency: str = "INR") -> dict:  # type: ignore[type-arg]
        counter["n"] += 1
        return {"id": f"order_test{counter['n']}", "amount": amount_paise, "currency": currency}

    monkeypatch.setattr("app.services.razorpay_service.create_order", fake_create_order)


def _checkout_setup(client: TestClient, sales, customer, payload) -> int:  # type: ignore[no-untyped-def]
    pid = client.post("/products", json=payload, headers=auth(sales)).json()["id"]
    client.post("/cart/items", json={"product_id": pid, "quantity": 2}, headers=auth(customer))
    return int(pid)


def test_empty_cart_cannot_checkout(client: TestClient, customer) -> None:  # type: ignore[no-untyped-def]
    assert client.post("/payments/create-order", headers=auth(customer)).status_code == 400


def test_full_payment_flow(client: TestClient, admin, sales, customer, product_payload) -> None:  # type: ignore[no-untyped-def]
    _checkout_setup(client, sales, customer, product_payload)
    h = auth(customer)

    r = client.post("/payments/create-order", headers=h)
    assert r.status_code == 200
    data = r.json()
    assert data["amount"] == 99900  # 2 x 499.50 in paise, computed server-side
    assert data["key_id"] == "rzp_test_dummy"

    # Not an order yet: unpaid checkouts stay hidden and the cart is untouched
    assert client.get("/orders/my", headers=h).json() == []
    assert client.get("/cart", headers=h).json()["count"] == 2

    rz_order = data["razorpay_order_id"]
    r = client.post(
        "/payments/verify",
        json={
            "razorpay_order_id": rz_order,
            "razorpay_payment_id": "pay_123",
            "razorpay_signature": _sign(rz_order, "pay_123"),
        },
        headers=h,
    )
    assert r.status_code == 200
    assert r.json()["status"] == "paid" and r.json()["total_amount"] == 999.0

    assert client.get("/cart", headers=h).json()["count"] == 0
    my_orders = client.get("/orders/my", headers=h).json()
    assert len(my_orders) == 1 and my_orders[0]["items"][0]["quantity"] == 2

    seller_orders = client.get("/orders/seller", headers=auth(sales)).json()
    assert len(seller_orders) == 1 and seller_orders[0]["customer_email"] == customer.email

    all_orders = client.get("/orders", headers=auth(admin)).json()
    assert len(all_orders) == 1
    stats = client.get("/orders/stats", headers=auth(admin)).json()
    assert stats["total_orders"] == 1 and stats["total_sales"] == 999.0

    r = client.patch(
        f"/orders/{all_orders[0]['id']}/status", json={"status": "shipped"}, headers=auth(admin)
    )
    assert r.status_code == 200 and r.json()["status"] == "shipped"


def test_forged_signature_is_rejected(client: TestClient, sales, customer, product_payload) -> None:  # type: ignore[no-untyped-def]
    _checkout_setup(client, sales, customer, product_payload)
    h = auth(customer)
    rz_order = client.post("/payments/create-order", headers=h).json()["razorpay_order_id"]

    r = client.post(
        "/payments/verify",
        json={
            "razorpay_order_id": rz_order,
            "razorpay_payment_id": "pay_fake",
            "razorpay_signature": "0" * 64,
        },
        headers=h,
    )
    assert r.status_code == 400
    assert client.get("/orders/my", headers=h).json() == []
    assert client.get("/cart", headers=h).json()["count"] == 2


def test_cannot_verify_someone_elses_order(
    client: TestClient, make_user, sales, customer, product_payload
) -> None:  # type: ignore[no-untyped-def]
    from app.models import Role

    _checkout_setup(client, sales, customer, product_payload)
    rz_order = client.post("/payments/create-order", headers=auth(customer)).json()[
        "razorpay_order_id"
    ]
    stranger = make_user(Role.USER, "stranger@test.com")
    r = client.post(
        "/payments/verify",
        json={
            "razorpay_order_id": rz_order,
            "razorpay_payment_id": "pay_1",
            "razorpay_signature": _sign(rz_order, "pay_1"),
        },
        headers=auth(stranger),
    )
    assert r.status_code == 404


def test_sales_only_sees_orders_with_their_products(
    client: TestClient, make_user, sales, customer, product_payload
) -> None:  # type: ignore[no-untyped-def]
    from app.models import Role

    other = make_user(Role.SALES, "sales2@test.com")
    _checkout_setup(client, sales, customer, product_payload)
    h = auth(customer)
    rz_order = client.post("/payments/create-order", headers=h).json()["razorpay_order_id"]
    client.post(
        "/payments/verify",
        json={
            "razorpay_order_id": rz_order,
            "razorpay_payment_id": "pay_1",
            "razorpay_signature": _sign(rz_order, "pay_1"),
        },
        headers=h,
    )
    assert len(client.get("/orders/seller", headers=auth(sales)).json()) == 1
    assert client.get("/orders/seller", headers=auth(other)).json() == []
