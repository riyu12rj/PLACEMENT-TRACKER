"""Model behaviour: passwords and cascading deletes."""
from datetime import date

from app.extensions import db
from app.models import Application, Interview


def test_check_password_accepts_only_the_right_one(make_user):
    user = make_user()
    assert user.check_password("password123")
    assert not user.check_password("password124")


def test_deleting_a_user_deletes_their_records(make_user):
    user = make_user()
    db.session.add(Application(
        user_id=user.id, company_name="Acme", job_role="Intern", job_category="Other",
        job_type="Internship", status="Applied", application_date=date.today(),
    ))
    db.session.add(Interview(
        user_id=user.id, company_name="Acme", job_role="Intern", round_name="R1",
        interview_date=date.today(), mode="Online", status="Scheduled",
    ))
    db.session.commit()

    db.session.delete(user)
    db.session.commit()

    assert Application.query.count() == 0
    assert Interview.query.count() == 0
