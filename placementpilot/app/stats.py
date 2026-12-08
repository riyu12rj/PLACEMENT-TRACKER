"""
stats.py - Calculates every number shown on the dashboard and analytics pages.

All queries are filtered by user_id, so each user only sees their own statistics.
Nothing is hard-coded: every value is calculated from the database records.
"""
from collections import Counter
from datetime import date, datetime, time

from .models import (
    APPLICATION_STATUSES,
    JOB_CATEGORIES,
    Application,
    Interview,
    PreparationTask,
)


def _pct(part, whole):
    """Return part as a percentage of whole, to 1 decimal place. None if whole is 0."""
    if not whole:
        return None
    return round(part / whole * 100, 1)


def _last_12_months(today):
    """Return the last 12 months as 'YYYY-MM' keys, oldest first."""
    year, month = today.year, today.month
    keys = []
    for _ in range(12):
        keys.append(f"{year:04d}-{month:02d}")
        month -= 1
        if month == 0:
            month, year = 12, year - 1
    return list(reversed(keys))


def build_stats(user_id):
    """Collect every statistic for one user into a single dictionary."""
    today = date.today()

    apps = (
        Application.query.filter_by(user_id=user_id)
        .order_by(Application.created_at.desc())
        .all()
    )
    interviews = Interview.query.filter_by(user_id=user_id).all()
    tasks = PreparationTask.query.filter_by(user_id=user_id).all()

    # ---- Summary numbers ----
    total = len(apps)
    status_counts = Counter(a.status for a in apps)
    offers = status_counts.get("Offer", 0)
    rejected = status_counts.get("Rejected", 0)

    scheduled = [i for i in interviews if i.status == "Scheduled"]
    upcoming = sorted(
        [i for i in scheduled if i.interview_date >= today],
        key=lambda i: (i.interview_date, i.interview_time or time.min),
    )

    # ---- Interview funnel ----
    # An application "reached interview" if its status is Interview or Offer,
    # or if at least one interview record is linked to it.
    app_ids = {a.id for a in apps}
    reached_ids = {a.id for a in apps if a.status in ("Interview", "Offer")}
    reached_ids |= {i.application_id for i in interviews if i.application_id in app_ids}
    reached = len(reached_ids)

    # ---- Monthly trend (by application date, or date added when no date is set) ----
    month_counts = Counter()
    for a in apps:
        day = a.application_date or a.created_at.date()
        month_counts[day.strftime("%Y-%m")] += 1
    months = _last_12_months(today)

    # ---- Job categories ----
    category_counts = Counter(a.job_category for a in apps)

    # ---- Company breakdown (top 10 by number of applications) ----
    companies = {}
    for a in apps:
        row = companies.setdefault(
            a.company_name,
            {"company": a.company_name, "applications": 0, "reached": 0, "offers": 0},
        )
        row["applications"] += 1
        if a.id in reached_ids:
            row["reached"] += 1
        if a.status == "Offer":
            row["offers"] += 1
    company_rows = sorted(companies.values(), key=lambda c: (-c["applications"], c["company"]))[:10]

    # ---- Preparation progress ----
    prep_total = len(tasks)
    prep_done = sum(1 for t in tasks if t.is_completed)

    return {
        "total": total,
        "offers": offers,
        "rejected": rejected,
        "interview_total": len(interviews),
        "interviews_scheduled": len(scheduled),
        "upcoming_count": len(upcoming),
        "upcoming_interviews": upcoming[:5],
        "recent_applications": apps[:5],
        "reached_interview": reached,
        "success_rate": _pct(offers, total),
        "interview_rate": _pct(reached, total),
        "conversion_rate": _pct(offers, reached),
        "top_categories": [
            (cat, n) for cat, n in category_counts.most_common() if n > 0
        ],
        "company_rows": company_rows,
        "prep_total": prep_total,
        "prep_done": prep_done,
        "prep_percent": _pct(prep_done, prep_total) or 0,
        # Data for Chart.js. Sent to the browser as JSON.
        "chart": {
            "monthly": {
                "labels": [datetime.strptime(k, "%Y-%m").strftime("%b %Y") for k in months],
                "values": [month_counts.get(k, 0) for k in months],
            },
            "status": {
                "labels": APPLICATION_STATUSES,
                "values": [status_counts.get(s, 0) for s in APPLICATION_STATUSES],
            },
            "category": {
                "labels": JOB_CATEGORIES,
                "values": [category_counts.get(c, 0) for c in JOB_CATEGORIES],
            },
            "funnel": {
                "labels": ["Applications", "Reached interview", "Offers"],
                "values": [total, reached, offers],
            },
        },
    }
