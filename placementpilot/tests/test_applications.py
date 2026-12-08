"""Application tracker: create, edit, delete, validation and ownership."""
from datetime import date, timedelta

from app.extensions import db
from app.models import Application


def _form(**overrides):
    data = {
        "company_name": "Acme", "job_role": "Python Intern",
        "job_category": "Software Development", "job_type": "Internship",
        "status": "Applied", "resume_id": "0",
        "application_date": date.today().isoformat(),
    }
    data.update(overrides)
    return data


def test_create_and_view_application(logged_in):
    response = logged_in.post("/applications/new", data=_form())
    assert response.status_code == 302
    application = Application.query.first()
    assert application.company_name == "Acme"
    assert b"Acme" in logged_in.get(f"/applications/{application.id}").data


def test_optional_fields_can_be_left_out(logged_in):
    """Regression test: leaving optional fields out used to crash the form."""
    response = logged_in.post("/applications/new", data={
        "company_name": "Acme", "job_role": "Intern", "job_category": "Other",
        "job_type": "Internship", "status": "Applied", "resume_id": "0",
    })
    assert response.status_code == 302


def test_deadline_before_application_date_is_rejected(logged_in):
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    response = logged_in.post("/applications/new", data=_form(deadline=yesterday))
    assert response.status_code == 200
    assert b"cannot be before" in response.data
    assert Application.query.count() == 0


def test_edit_changes_status(logged_in):
    logged_in.post("/applications/new", data=_form())
    application = Application.query.first()
    logged_in.post(f"/applications/{application.id}/edit", data=_form(status="Offer"))
    db.session.refresh(application)
    assert application.status == "Offer"


def test_delete_removes_application(logged_in):
    logged_in.post("/applications/new", data=_form())
    application = Application.query.first()
    logged_in.post(f"/applications/{application.id}/delete")
    assert Application.query.count() == 0


def test_other_user_cannot_view_or_delete(client, make_user):
    owner = make_user(email="owner@example.com")
    make_user(email="intruder@example.com")
    secret = Application(user_id=owner.id, company_name="Secret Co", job_role="Role",
                         job_category="Other", job_type="Internship", status="Applied")
    db.session.add(secret)
    db.session.commit()

    client.post("/auth/login", data={"email": "intruder@example.com", "password": "password123"})
    assert client.get(f"/applications/{secret.id}").status_code == 404
    assert client.post(f"/applications/{secret.id}/delete").status_code == 404
    assert Application.query.count() == 1
