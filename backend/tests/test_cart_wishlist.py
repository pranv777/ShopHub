from fastapi.testclient import TestClient

from tests.conftest import auth


def _product(client: TestClient, sales, payload) -> int:  # type: ignore[no-untyped-def]
    return int(client.post("/products", json=payload, headers=auth(sales)).json()["id"])


def test_cart_flow(client: TestClient, sales, customer, product_payload) -> None:  # type: ignore[no-untyped-def]
    pid = _product(client, sales, product_payload)
    h = auth(customer)

    r = client.post("/cart/items", json={"product_id": pid, "quantity": 2}, headers=h)
    assert r.status_code == 200 and r.json()["count"] == 2
    r = client.post("/cart/items", json={"product_id": pid}, headers=h)
    assert r.json()["count"] == 3

    r = client.put(f"/cart/items/{pid}", json={"quantity": 5}, headers=h)
    assert r.json()["count"] == 5 and r.json()["total"] == 2497.5

    assert client.delete(f"/cart/items/{pid}", headers=h).json()["count"] == 0


def test_cart_and_wishlist_are_customer_only(
    client: TestClient, sales, admin, product_payload
) -> None:  # type: ignore[no-untyped-def]
    pid = _product(client, sales, product_payload)
    for u in (sales, admin):
        assert client.get("/cart", headers=auth(u)).status_code == 403
        assert client.post(f"/wishlist/{pid}", headers=auth(u)).status_code == 403
    assert client.get("/cart").status_code == 401


def test_cart_unknown_product(client: TestClient, customer) -> None:  # type: ignore[no-untyped-def]
    r = client.post("/cart/items", json={"product_id": 999}, headers=auth(customer))
    assert r.status_code == 404


def test_wishlist_add_remove_is_idempotent(
    client: TestClient, sales, customer, product_payload
) -> None:  # type: ignore[no-untyped-def]
    pid = _product(client, sales, product_payload)
    h = auth(customer)
    assert len(client.post(f"/wishlist/{pid}", headers=h).json()) == 1
    assert len(client.post(f"/wishlist/{pid}", headers=h).json()) == 1
    assert client.get("/wishlist", headers=h).json()[0]["id"] == pid
    assert client.delete(f"/wishlist/{pid}", headers=h).json() == []
