"""Dashboard and analytics numbers, checked against the documented formulas."""
from datetime import date, timedelta

from app.extensions import db
from app.models import Application, Interview
from app.stats import build_stats


def _add_application(user, status, **extra):
    application = Application(
        user_id=user.id, company_name="Co", job_role="Role",
        job_category=extra.pop("category", "Software Development"), job_type="Internship",
        status=status, application_date=date.today(), **extra,
    )
    db.session.add(application)
    db.session.commit()
    return application


def test_empty_account_has_no_rates(make_user):
    stats = build_stats(make_user().id)
    assert stats["total"] == 0
    assert stats["success_rate"] is None
    assert stats["conversion_rate"] is None


def test_rates_match_the_documented_formulas(make_user):
    user = make_user()
    _add_application(user, "Offer")
    _add_application(user, "Interview")
    _add_application(user, "Rejected")
    _add_application(user, "Applied")

    stats = build_stats(user.id)
    assert stats["total"] == 4
    assert stats["offers"] == 1
    assert stats["rejected"] == 1
    assert stats["reached_interview"] == 2
    assert stats["success_rate"] == 25.0      # 1 offer / 4 applications
    assert stats["interview_rate"] == 50.0    # 2 reached / 4 applications
    assert stats["conversion_rate"] == 50.0   # 1 offer / 2 reached


def test_linked_interview_counts_as_reaching_interview(make_user):
    user = make_user()
    application = _add_application(user, "Rejected")
    db.session.add(Interview(
        user_id=user.id, application_id=application.id, company_name="Co", job_role="Role",
        round_name="R1", interview_date=date.today(), mode="Online", status="Completed",
    ))
    db.session.commit()

    stats = build_stats(user.id)
    assert stats["reached_interview"] == 1
    assert stats["conversion_rate"] == 0.0


def test_stats_only_include_the_current_users_records(make_user):
    first = make_user(email="first@example.com")
    second = make_user(email="second@example.com")
    _add_application(first, "Offer")
    _add_application(second, "Applied")

    stats = build_stats(first.id)
    assert stats["total"] == 1
    assert stats["offers"] == 1


def test_only_future_scheduled_interviews_are_upcoming(make_user):
    user = make_user()
    common = dict(user_id=user.id, company_name="Co", job_role="Role", round_name="R1",
                  mode="Online", status="Scheduled")
    db.session.add(Interview(interview_date=date.today() + timedelta(days=2), **common))
    db.session.add(Interview(interview_date=date.today() - timedelta(days=2), **common))
    db.session.commit()

    assert build_stats(user.id)["upcoming_count"] == 1
