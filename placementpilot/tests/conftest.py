"""
conftest.py - Shared test setup.

Every test gets a fresh SQLite database and upload folder in a temporary
directory, so tests never touch your real placementpilot.db.
"""
import pytest

from app import create_app
from app.api import create_api_token
from app.extensions import db
from app.models import User
from config import Config


class TestConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = False      # Forms are tested without CSRF tokens
    SECRET_KEY = "test-secret-key"
    SESSION_COOKIE_SECURE = False


@pytest.fixture
def app(tmp_path):
    class Settings(TestConfig):
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{tmp_path / 'test.db'}"
        UPLOAD_FOLDER = str(tmp_path / "uploads")

    application = create_app(Settings)
    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def make_user(app):
    def _make(email="user@example.com", password="password123", name="Test User"):
        user = User(name=name, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        return user
    return _make


@pytest.fixture
def logged_in(client, make_user):
    """A test client that is already logged in as user@example.com."""
    make_user()
    client.post("/auth/login", data={"email": "user@example.com", "password": "password123"})
    return client


@pytest.fixture
def token_headers():
    """Returns a function that creates an API token for a user and gives the auth header."""
    def _headers(user):
        raw_token, _ = create_api_token(user, "pytest")
        return {"Authorization": f"Bearer {raw_token}"}
    return _headers
