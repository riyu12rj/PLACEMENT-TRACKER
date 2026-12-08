"""Registration, login, logout and access control."""
from app.models import User


def test_register_stores_hashed_password(client):
    response = client.post("/auth/register", data={
        "name": "New User", "email": "new@example.com",
        "password": "password123", "confirm_password": "password123",
    })
    assert response.status_code == 302
    user = User.query.filter_by(email="new@example.com").first()
    assert user is not None
    assert user.password_hash != "password123"
    assert user.check_password("password123")


def test_duplicate_email_is_rejected(client, make_user):
    make_user(email="dup@example.com")
    response = client.post("/auth/register", data={
        "name": "Second", "email": "dup@example.com",
        "password": "password123", "confirm_password": "password123",
    })
    assert response.status_code == 200
    assert b"already exists" in response.data


def test_wrong_password_is_rejected(client, make_user):
    make_user()
    response = client.post("/auth/login", data={"email": "user@example.com", "password": "wrong-password"})
    assert b"Invalid email or password" in response.data


def test_protected_page_redirects_when_logged_out(client):
    response = client.get("/dashboard")
    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


def test_logout_requires_post(logged_in):
    assert logged_in.get("/auth/logout").status_code == 405


def test_external_next_url_is_ignored(client, make_user):
    make_user()
    response = client.post(
        "/auth/login?next=https://evil.example.com",
        data={"email": "user@example.com", "password": "password123"},
    )
    assert response.status_code == 302
    assert "evil.example.com" not in response.headers["Location"]
