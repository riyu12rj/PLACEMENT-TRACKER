"""
routes/applications.py - The placement tracker: list, add, view, edit and delete.

Every route requires login, and every record is checked for ownership
with get_owned_or_404().
"""
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import or_

from ..extensions import db
from ..forms import ApplicationForm
from ..models import APPLICATION_STATUSES, JOB_CATEGORIES, Application
from ..utils import get_owned_or_404

applications_bp = Blueprint("applications", __name__, url_prefix="/applications")

SORT_OPTIONS = {"newest": "Newest first", "oldest": "Oldest first"}


def _load_resume_choices(form):
    """Fill the resume dropdown with this user's resumes. Resume pages arrive in Phase 6."""
    form.resume_id.choices = [(0, "No resume selected")] + [
        (resume.id, resume.name) for resume in current_user.resumes
    ]


def _copy_form_to_application(form, application):
    """Copy the validated form values onto an Application object."""
    application.company_name = form.company_name.data.strip()
    application.job_role = form.job_role.data.strip()
    application.job_category = form.job_category.data
    application.job_type = form.job_type.data
    application.job_location = (form.job_location.data or '').strip() or None
    application.job_url = (form.job_url.data or '').strip() or None
    application.job_description = form.job_description.data or None
    application.application_date = form.application_date.data
    application.deadline = form.deadline.data
    application.resume_id = form.resume_id.data or None   # 0 means no resume
    application.status = form.status.data
    application.notes = form.notes.data or None


@applications_bp.route("/")
@login_required
def list_applications():
    """Table of this user's applications, with search, filters and sorting."""
    search = request.args.get("q", "").strip()
    status = request.args.get("status", "")
    category = request.args.get("category", "")
    sort = request.args.get("sort", "newest")

    # Always start from this user's records only
    query = Application.query.filter_by(user_id=current_user.id)

    if search:
        pattern = f"%{search}%"
        query = query.filter(
            or_(Application.company_name.ilike(pattern), Application.job_role.ilike(pattern))
        )
    # Only accept values from our known lists, so random input is ignored
    if status in APPLICATION_STATUSES:
        query = query.filter(Application.status == status)
    if category in JOB_CATEGORIES:
        query = query.filter(Application.job_category == category)

    if sort == "oldest":
        query = query.order_by(Application.application_date.asc(), Application.id.asc())
    else:
        sort = "newest"
        query = query.order_by(Application.application_date.desc(), Application.id.desc())

    return render_template(
        "applications/list.html",
        applications=query.all(),
        search=search,
        status=status,
        category=category,
        sort=sort,
        statuses=APPLICATION_STATUSES,
        categories=JOB_CATEGORIES,
        sort_options=SORT_OPTIONS,
        has_filters=bool(search or status or category),
    )


@applications_bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    """Add a new application."""
    form = ApplicationForm()
    _load_resume_choices(form)

    if form.validate_on_submit():
        application = Application(user_id=current_user.id)
        _copy_form_to_application(form, application)
        db.session.add(application)
        db.session.commit()
        flash("Application added.", "success")
        return redirect(url_for("applications.detail", app_id=application.id))

    return render_template(
        "applications/form.html",
        form=form,
        heading="Add application",
        cancel_url=url_for("applications.list_applications"),
    )


@applications_bp.route("/<int:app_id>")
@login_required
def detail(app_id):
    """Full details of one application."""
    application = get_owned_or_404(Application, app_id)
    return render_template("applications/detail.html", application=application)


@applications_bp.route("/<int:app_id>/edit", methods=["GET", "POST"])
@login_required
def edit(app_id):
    """Edit an existing application."""
    application = get_owned_or_404(Application, app_id)

    if request.method == "GET":
        # Pre-fill the form with the saved values
        form = ApplicationForm(obj=application)
        form.resume_id.data = application.resume_id or 0
    else:
        form = ApplicationForm()

    _load_resume_choices(form)

    if form.validate_on_submit():
        _copy_form_to_application(form, application)
        db.session.commit()
        flash("Application updated.", "success")
        return redirect(url_for("applications.detail", app_id=application.id))

    return render_template(
        "applications/form.html",
        form=form,
        heading="Edit application",
        cancel_url=url_for("applications.detail", app_id=application.id),
    )


@applications_bp.route("/<int:app_id>/delete", methods=["POST"])
@login_required
def delete(app_id):
    """Delete an application. The confirmation dialog is shown on the detail page."""
    application = get_owned_or_404(Application, app_id)
    label = f"{application.job_role} at {application.company_name}"  # Save before deleting
    db.session.delete(application)
    db.session.commit()
    flash(f"Deleted: {label}.", "info")
    return redirect(url_for("applications.list_applications"))
