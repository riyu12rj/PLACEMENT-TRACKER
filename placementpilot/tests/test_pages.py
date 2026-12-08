"""Every logged-in page loads, and security headers are present."""
import pytest

PAGES = [
    "/", "/dashboard", "/applications/", "/applications/new", "/analytics/",
    "/pipeline/", "/interviews/", "/interviews/new", "/prep/", "/prep/new",
    "/resumes/", "/resumes/new", "/account/api-tokens",
]


@pytest.mark.parametrize("url", PAGES)
def test_page_loads_for_logged_in_user(logged_in, url):
    assert logged_in.get(url).status_code == 200


def test_security_headers_are_set(client):
    response = client.get("/")
    assert "default-src 'self'" in response.headers["Content-Security-Policy"]
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["X-Content-Type-Options"] == "nosniff"


def test_no_inline_event_handlers_in_pages(logged_in):
    assert b"onsubmit=" not in logged_in.get("/prep/").data
