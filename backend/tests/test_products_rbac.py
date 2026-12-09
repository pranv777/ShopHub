from fastapi.testclient import TestClient

from app.models import Role
from tests.conftest import auth


def test_public_can_list_but_not_create(client: TestClient, product_payload) -> None:  # type: ignore[no-untyped-def]
    assert client.get("/products").status_code == 200
    assert client.post("/products", json=product_payload).status_code == 401


def test_plain_user_cannot_create_product(client: TestClient, customer, product_payload) -> None:  # type: ignore[no-untyped-def]
    r = client.post("/products", json=product_payload, headers=auth(customer))
    assert r.status_code == 403


def test_sales_creates_and_owns_product(client: TestClient, sales, product_payload) -> None:  # type: ignore[no-untyped-def]
    r = client.post("/products", json=product_payload, headers=auth(sales))
    assert r.status_code == 201
    assert r.json()["seller_id"] == sales.id
    assert r.json()["price"] == 499.5


def test_product_image_must_be_cloudinary_url(client: TestClient, sales, product_payload) -> None:  # type: ignore[no-untyped-def]
    product_payload["image_url"] = "https://evil.example.com/x.jpg"
    r = client.post("/products", json=product_payload, headers=auth(sales))
    assert r.status_code == 422


def test_sales_cannot_modify_other_sellers_product(
    client: TestClient, make_user, sales, product_payload
) -> None:  # type: ignore[no-untyped-def]
    other = make_user(Role.SALES, "sales2@test.com")
    pid = client.post("/products", json=product_payload, headers=auth(sales)).json()["id"]

    r = client.put(f"/products/{pid}", json={"name": "Hacked"}, headers=auth(other))
    assert r.status_code == 403
    assert client.delete(f"/products/{pid}", headers=auth(other)).status_code == 403

    r = client.put(f"/products/{pid}", json={"name": "Renamed"}, headers=auth(sales))
    assert r.status_code == 200 and r.json()["name"] == "Renamed"


def test_admin_can_edit_and_delete_any_product(
    client: TestClient, admin, sales, product_payload
) -> None:  # type: ignore[no-untyped-def]
    pid = client.post("/products", json=product_payload, headers=auth(sales)).json()["id"]
    assert (
        client.put(f"/products/{pid}", json={"price": "10"}, headers=auth(admin)).status_code == 200
    )
    assert client.delete(f"/products/{pid}", headers=auth(admin)).status_code == 204
    assert client.get(f"/products/{pid}").status_code == 404


def test_manage_list_scoped_by_role(
    client: TestClient, make_user, admin, sales, product_payload
) -> None:  # type: ignore[no-untyped-def]
    other = make_user(Role.SALES, "sales2@test.com")
    client.post("/products", json=product_payload, headers=auth(sales))
    client.post("/products", json=product_payload, headers=auth(other))
    assert len(client.get("/products/manage", headers=auth(sales)).json()) == 1
    assert len(client.get("/products/manage", headers=auth(admin)).json()) == 2


def test_search_and_filters(client: TestClient, sales, product_payload) -> None:  # type: ignore[no-untyped-def]
    h = auth(sales)
    for name, price, cat in [
        ("Blue Shirt", "500", "Fashion"),
        ("Red Shirt", "1500", "Fashion"),
        ("Pan", "800", "Home"),
    ]:
        client.post(
            "/products",
            json={**product_payload, "name": name, "price": price, "category": cat},
            headers=h,
        )

    assert client.get("/products", params={"q": "shirt"}).json()["total"] == 2
    assert client.get("/products", params={"category": "home"}).json()["total"] == 1
    assert (
        client.get("/products", params={"min_price": 600, "max_price": 1000}).json()["total"] == 1
    )
    prices = [
        p["price"] for p in client.get("/products", params={"sort": "price_desc"}).json()["items"]
    ]
    assert prices == sorted(prices, reverse=True)
    assert set(client.get("/products/categories").json()) == {"Fashion", "Home"}


def test_upload_signature_is_seller_only(client: TestClient, customer, sales) -> None:  # type: ignore[no-untyped-def]
    assert client.get("/products/upload-signature", headers=auth(customer)).status_code == 403
    r = client.get("/products/upload-signature", headers=auth(sales))
    assert r.status_code == 200
    assert r.json()["cloud_name"] == "democloud" and "api_secret" not in r.json()


def test_admin_only_endpoints(client: TestClient, admin, sales, customer) -> None:  # type: ignore[no-untyped-def]
    for u in (sales, customer):
        assert client.get("/users", headers=auth(u)).status_code == 403
        assert client.get("/orders", headers=auth(u)).status_code == 403
        assert client.get("/orders/stats", headers=auth(u)).status_code == 403
    assert client.get("/users", headers=auth(admin)).status_code == 200


def test_admin_changes_roles_but_not_own(client: TestClient, admin, customer) -> None:  # type: ignore[no-untyped-def]
    r = client.patch(f"/users/{customer.id}", json={"role": "sales"}, headers=auth(admin))
    assert r.status_code == 200 and r.json()["role"] == "sales"
    assert (
        client.patch(f"/users/{admin.id}", json={"role": "user"}, headers=auth(admin)).status_code
        == 400
    )
