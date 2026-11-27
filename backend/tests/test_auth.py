"""Tests for registration, login, JWT protection, and password safety."""

from fastapi.testclient import TestClient

from tests.conftest import register_and_auth


def test_register_login_and_me(client: TestClient) -> None:
    """Registering creates a user, returns JWT, and never exposes password_hash."""
    headers, user = register_and_auth(client, "alice", "pass1234")
    assert user["username"] == "alice"
    assert user["currency"] == "INR"
    assert "password_hash" not in user

    login_resp = client.post("/auth/login", json={"username": "alice", "password": "pass1234"})
    assert login_resp.status_code == 200
    assert "access_token" in login_resp.json()

    me_resp = client.get("/auth/me", headers=headers)
    assert me_resp.status_code == 200
    assert me_resp.json()["username"] == "alice"


def test_invalid_login_and_unauthenticated_access(client: TestClient) -> None:
    """Invalid passwords return 401 and protected routes require a token."""
    register_and_auth(client, "bob", "pass1234")
    bad_resp = client.post("/auth/login", json={"username": "bob", "password": "wrong"})
    assert bad_resp.status_code == 401

    unauth_resp = client.get("/expenses")
    assert unauth_resp.status_code == 401


def test_health_endpoint(client: TestClient) -> None:
    """Health endpoint returns ok without authentication."""
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_profile_update_password_change_and_user_search(client: TestClient) -> None:
    """Users can update currency/username, change password, and search by display_name."""
    headers, _ = register_and_auth(client, "alice", "pass1234")
    register_and_auth(client, "rohit_k", "pass1234")

    upd = client.put("/auth/me", headers=headers, json={"currency": "USD", "display_name": "Alice Cooper"})
    assert upd.status_code == 200
    assert upd.json()["currency"] == "USD"
    assert upd.json()["display_name"] == "Alice Cooper"

    pw = client.post("/auth/change-password", headers=headers, json={"current_password": "pass1234", "new_password": "newpass99"})
    assert pw.status_code == 204
    assert client.post("/auth/login", json={"username": "alice", "password": "newpass99"}).status_code == 200

    search = client.get("/auth/users/search?q=Rohit", headers=headers)
    assert search.status_code == 200
    assert any(u["username"] == "rohit_k" for u in search.json())
