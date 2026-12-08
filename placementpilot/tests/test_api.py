"""REST API: authentication, validation, ownership, status codes and stats."""
from datetime import date

from app.extensions import db
from app.models import Application

APP_PAYLOAD = {
    "company_name": "Acme", "job_role": "Python Intern", "job_category": "Software Development",
    "job_type": "Internship", "status": "Applied",
}


def test_requests_without_a_token_are_rejected(client):
    assert client.get("/api/v1/applications").status_code == 401


def test_invalid_token_is_rejected(client):
    response = client.get("/api/v1/applications", headers={"Authorization": "Bearer pp_nope"})
    assert response.status_code == 401


def test_create_returns_201_with_location(client, make_user, token_headers):
    headers = token_headers(make_user())
    response = client.post("/api/v1/applications", headers=headers, json=APP_PAYLOAD)
    assert response.status_code == 201
    assert response.headers["Location"].endswith(f"/api/v1/applications/{response.json['id']}")


def test_invalid_fields_return_422_with_details(client, make_user, token_headers):
    headers = token_headers(make_user())
    response = client.post("/api/v1/applications", headers=headers,
                           json={"company_name": "Acme", "status": "Nope", "bogus": 1})
    assert response.status_code == 422
    details = response.json["error"]["details"]
    assert "status" in details and "job_role" in details and "_unknown_fields" in details


def test_malformed_json_returns_400(client, make_user, token_headers):
    headers = token_headers(make_user())
    response = client.post("/api/v1/applications", headers=headers, data="not json")
    assert response.status_code == 400


def test_pagination_reports_total(client, make_user, token_headers):
    user = make_user()
    headers = token_headers(user)
    for _ in range(3):
        client.post("/api/v1/applications", headers=headers, json=APP_PAYLOAD)
    response = client.get("/api/v1/applications?per_page=2&page=1", headers=headers)
    assert response.json["total"] == 3
    assert len(response.json["items"]) == 2


def test_other_users_records_are_404(client, make_user, token_headers):
    owner = make_user(email="owner@example.com")
    intruder = make_user(email="intruder@example.com")
    created = client.post("/api/v1/applications", headers=token_headers(owner), json=APP_PAYLOAD)
    app_id = created.json["id"]

    other = token_headers(intruder)
    assert client.get(f"/api/v1/applications/{app_id}", headers=other).status_code == 404
    assert client.patch(f"/api/v1/applications/{app_id}", headers=other,
                        json={"status": "Offer"}).status_code == 404
    assert client.delete(f"/api/v1/applications/{app_id}", headers=other).status_code == 404


def test_patch_updates_only_given_fields(client, make_user, token_headers):
    headers = token_headers(make_user())
    app_id = client.post("/api/v1/applications", headers=headers, json=APP_PAYLOAD).json["id"]
    response = client.patch(f"/api/v1/applications/{app_id}", headers=headers, json={"status": "Interview"})
    assert response.status_code == 200
    assert response.json["status"] == "Interview"
    assert response.json["job_role"] == "Python Intern"


def test_delete_returns_204_then_404(client, make_user, token_headers):
    headers = token_headers(make_user())
    app_id = client.post("/api/v1/applications", headers=headers, json=APP_PAYLOAD).json["id"]
    assert client.delete(f"/api/v1/applications/{app_id}", headers=headers).status_code == 204
    assert client.get(f"/api/v1/applications/{app_id}", headers=headers).status_code == 404


def test_stats_endpoint_returns_numbers(client, make_user, token_headers):
    user = make_user()
    headers = token_headers(user)
    client.post("/api/v1/applications", headers=headers, json={**APP_PAYLOAD, "status": "Offer"})
    response = client.get("/api/v1/stats", headers=headers)
    assert response.status_code == 200
    assert response.json["total"] == 1 and response.json["offers"] == 1


def test_revoked_token_stops_working(client, make_user, app):
    from app.api import create_api_token
    from app.models import ApiToken
    user = make_user()
    raw, token = create_api_token(user, "temp")
    headers = {"Authorization": f"Bearer {raw}"}
    assert client.get("/api/v1/stats", headers=headers).status_code == 200
    db.session.delete(token)
    db.session.commit()
    assert client.get("/api/v1/stats", headers=headers).status_code == 401
