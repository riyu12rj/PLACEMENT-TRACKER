"""'Try the demo' sandboxes: sample data, separate visitors, automatic cleanup."""
from datetime import timedelta

from app.extensions import db
from app.models import Application, User, utcnow


def test_try_demo_logs_in_with_sample_data(client):
    response = client.post("/demo")
    assert response.status_code == 302
    assert client.get("/dashboard").status_code == 200
    assert Application.query.count() == 10


def test_each_visitor_gets_a_separate_sandbox(app, client):
    client.post("/demo")
    other = app.test_client()
    other.post("/demo")

    guests = User.query.filter(User.email.startswith("guest-")).all()
    assert len(guests) == 2
    for guest in guests:
        assert Application.query.filter_by(user_id=guest.id).count() == 10


def test_expired_guest_accounts_are_deleted(client):
    old = User(name="Old guest", email="guest-old@sandbox.local",
               created_at=utcnow() - timedelta(days=2))
    old.set_password("unused-password")
    db.session.add(old)
    db.session.commit()

    client.post("/demo")
    assert User.query.filter_by(email="guest-old@sandbox.local").first() is None


def test_demo_button_is_on_login_and_home(client):
    assert b"Try the demo" in client.get("/auth/login").data
    assert b"Try the demo" in client.get("/").data
