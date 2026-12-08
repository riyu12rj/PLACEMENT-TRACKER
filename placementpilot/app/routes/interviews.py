"""
routes/interviews.py - Interview management: list, add, view, edit and delete.
"""
from datetime import date, time

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ..extensions import db
from ..forms import InterviewForm
from ..models import Application, Interview
from ..utils import get_owned_or_404

interviews_bp = Blueprint("interviews", __name__, url_prefix="/interviews")


def _when(item):
    """Sort key: interview date, then time (interviews without a time sort first)."""
    return (item.interview_date, item.interview_time or time.min)


def _load_application_choices(form):
    """Let the user link an interview to one of their applications (optional)."""
    applications = (
        Application.query.filter_by(user_id=current_user.id)
        .order_by(Application.company_name)
        .all()
    )
    form.application_id.choices = [(0, "Not linked to an application")] + [
        (a.id, f"{a.job_role} at {a.company_name}") for a in applications
    ]


def _copy_form_to_interview(form, interview):
    """Copy validated form values onto an Interview object."""
    interview.application_id = form.application_id.data or None
    interview.company_name = form.company_name.data.strip()
    interview.job_role = form.job_role.data.strip()
    interview.round_name = form.round_name.data.strip()
    interview.interview_date = form.interview_date.data
    interview.interview_time = form.interview_time.data
    interview.mode = form.mode.data
    interview.meeting_link = (form.meeting_link.data or '').strip() or None
    interview.status = form.status.data
    interview.preparation_notes = form.preparation_notes.data or None
    interview.feedback = form.feedback.data or None


@interviews_bp.route("/")
@login_required
def list_interviews():
    """Group interviews into upcoming, needs update, completed and cancelled."""
    today = date.today()
    items = Interview.query.filter_by(user_id=current_user.id).all()

    upcoming = sorted(
        [i for i in items if i.status == "Scheduled" and i.interview_date >= today],
        key=_when,
    )
    needs_update = sorted(
        [i for i in items if i.status == "Scheduled" and i.interview_date < today],
        key=_when,
        reverse=True,
    )
    completed = sorted([i for i in items if i.status == "Completed"], key=_when, reverse=True)
    cancelled = sorted([i for i in items if i.status == "Cancelled"], key=_when, reverse=True)

    return render_template(
        "interviews/list.html",
        upcoming=upcoming,
        needs_update=needs_update,
        completed=completed,
        cancelled=cancelled,
    )


@interviews_bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    """Add a new interview."""
    form = InterviewForm()
    _load_application_choices(form)

    if form.validate_on_submit():
        interview = Interview(user_id=current_user.id)
        _copy_form_to_interview(form, interview)
        db.session.add(interview)
        db.session.commit()
        flash("Interview added.", "success")
        return redirect(url_for("interviews.detail", interview_id=interview.id))

    return render_template(
        "interviews/form.html",
        form=form,
        heading="Add interview",
        cancel_url=url_for("interviews.list_interviews"),
    )


@interviews_bp.route("/<int:interview_id>")
@login_required
def detail(interview_id):
    """Full interview details, with a countdown if the interview is upcoming."""
    interview = get_owned_or_404(Interview, interview_id)
    is_upcoming = interview.status == "Scheduled" and interview.interview_date >= date.today()
    return render_template("interviews/detail.html", interview=interview, is_upcoming=is_upcoming)


@interviews_bp.route("/<int:interview_id>/edit", methods=["GET", "POST"])
@login_required
def edit(interview_id):
    """Edit an existing interview."""
    interview = get_owned_or_404(Interview, interview_id)

    if request.method == "GET":
        form = InterviewForm(obj=interview)
        form.application_id.data = interview.application_id or 0
    else:
        form = InterviewForm()

    _load_application_choices(form)

    if form.validate_on_submit():
        _copy_form_to_interview(form, interview)
        db.session.commit()
        flash("Interview updated.", "success")
        return redirect(url_for("interviews.detail", interview_id=interview.id))

    return render_template(
        "interviews/form.html",
        form=form,
        heading="Edit interview",
        cancel_url=url_for("interviews.detail", interview_id=interview.id),
    )


@interviews_bp.route("/<int:interview_id>/delete", methods=["POST"])
@login_required
def delete(interview_id):
    """Delete an interview after the user confirms in the modal dialog."""
    interview = get_owned_or_404(Interview, interview_id)
    label = f"{interview.round_name} with {interview.company_name}"
    db.session.delete(interview)
    db.session.commit()
    flash(f"Deleted: {label}.", "info")
    return redirect(url_for("interviews.list_interviews"))
