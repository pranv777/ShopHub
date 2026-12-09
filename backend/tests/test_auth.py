from fastapi.testclient import TestClient

from tests.conftest import auth


def test_register_login_and_me(client: TestClient) -> None:
    r = client.post(
        "/auth/register",
        json={"name": "Asha", "email": "Asha@Mail.com", "password": "Password123"},
    )
    assert r.status_code == 201
    assert r.json()["user"]["email"] == "asha@mail.com"
    assert r.json()["user"]["role"] == "user"

    r = client.post("/auth/login", json={"email": "asha@mail.com", "password": "Password123"})
    assert r.status_code == 200
    token = r.json()["access_token"]

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["name"] == "Asha"
    assert "password_hash" not in me.json()


def test_duplicate_email_rejected(client: TestClient) -> None:
    body = {"name": "A", "email": "dup@mail.com", "password": "Password123"}
    assert client.post("/auth/register", json=body).status_code == 201
    assert client.post("/auth/register", json=body).status_code == 409


def test_cannot_self_assign_admin_role(client: TestClient) -> None:
    r = client.post(
        "/auth/register",
        json={"name": "Eve", "email": "eve@mail.com", "password": "Password123", "role": "admin"},
    )
    assert r.status_code == 201
    assert r.json()["user"]["role"] == "user"


def test_wrong_password_and_missing_token(client: TestClient) -> None:
    client.post(
        "/auth/register", json={"name": "B", "email": "b@mail.com", "password": "Password123"}
    )
    assert (
        client.post("/auth/login", json={"email": "b@mail.com", "password": "nope"}).status_code
        == 401
    )
    assert client.get("/auth/me").status_code == 401
    assert client.get("/auth/me", headers={"Authorization": "Bearer garbage"}).status_code == 401


def test_deactivated_user_is_locked_out(client: TestClient, admin, customer) -> None:  # type: ignore[no-untyped-def]
    headers = auth(customer)
    assert client.get("/auth/me", headers=headers).status_code == 200
    r = client.patch(f"/users/{customer.id}", json={"is_active": False}, headers=auth(admin))
    assert r.status_code == 200
    assert client.get("/auth/me", headers=headers).status_code == 401
