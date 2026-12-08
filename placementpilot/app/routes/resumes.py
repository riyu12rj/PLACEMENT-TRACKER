"""
routes/resumes.py - Resume versions: named entries with highlighted skills and an optional file.
"""
import os

from flask import Blueprint, abort, flash, redirect, render_template, request, send_from_directory, url_for
from flask_login import current_user, login_required
from werkzeug.utils import secure_filename

from ..extensions import db
from ..files import delete_resume_file, resume_folder_and_name, save_resume_file
from ..forms import ResumeForm
from ..models import Resume
from ..utils import get_owned_or_404

resumes_bp = Blueprint("resumes", __name__, url_prefix="/resumes")


def _copy_form_to_resume(form, resume):
    resume.name = form.name.data.strip()
    resume.skills_highlighted = (form.skills_highlighted.data or '').strip() or None


@resumes_bp.route("/")
@login_required
def list_resumes():
    resumes = (
        Resume.query.filter_by(user_id=current_user.id)
        .order_by(Resume.created_at.desc())
        .all()
    )
    return render_template("resumes/list.html", resumes=resumes)


@resumes_bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    form = ResumeForm()
    if form.validate_on_submit():
        resume = Resume(user_id=current_user.id)
        _copy_form_to_resume(form, resume)

        if form.resume_file.data:
            try:
                resume.file_name = save_resume_file(form.resume_file.data, current_user.id)
            except ValueError as error:
                flash(str(error), "danger")
                return render_template(
                    "resumes/form.html", form=form, heading="Add resume version",
                    cancel_url=url_for("resumes.list_resumes"), current_file=None,
                )

        db.session.add(resume)
        db.session.commit()
        flash("Resume version saved.", "success")
        return redirect(url_for("resumes.list_resumes"))

    return render_template(
        "resumes/form.html",
        form=form,
        heading="Add resume version",
        cancel_url=url_for("resumes.list_resumes"),
        current_file=None,
    )


@resumes_bp.route("/<int:resume_id>/edit", methods=["GET", "POST"])
@login_required
def edit(resume_id):
    resume = get_owned_or_404(Resume, resume_id)
    if request.method == "GET":
        form = ResumeForm(obj=resume)
    else:
        form = ResumeForm()

    if form.validate_on_submit():
        _copy_form_to_resume(form, resume)

        if form.resume_file.data:
            try:
                new_file = save_resume_file(form.resume_file.data, current_user.id)
            except ValueError as error:
                flash(str(error), "danger")
                return render_template(
                    "resumes/form.html", form=form, heading="Edit resume version",
                    cancel_url=url_for("resumes.list_resumes"), current_file=resume.file_name,
                )
            # Replace the old file: remove it from disk once the new one is saved
            delete_resume_file(current_user.id, resume.file_name)
            resume.file_name = new_file

        db.session.commit()
        flash("Resume version updated.", "success")
        return redirect(url_for("resumes.list_resumes"))

    return render_template(
        "resumes/form.html",
        form=form,
        heading="Edit resume version",
        cancel_url=url_for("resumes.list_resumes"),
        current_file=resume.file_name,
    )


@resumes_bp.route("/<int:resume_id>/download")
@login_required
def download(resume_id):
    """Send the file to its owner only. Other users get a 404."""
    resume = get_owned_or_404(Resume, resume_id)
    if not resume.file_name:
        abort(404)

    folder, stored_name = resume_folder_and_name(current_user.id, resume.file_name)
    extension = os.path.splitext(stored_name)[1]
    # The download name uses the version name, e.g. "Python_Developer_v2.pdf"
    download_name = (secure_filename(resume.name) or "resume") + extension
    return send_from_directory(folder, stored_name, as_attachment=True, download_name=download_name)


@resumes_bp.route("/<int:resume_id>/delete", methods=["POST"])
@login_required
def delete(resume_id):
    resume = get_owned_or_404(Resume, resume_id)
    name = resume.name
    delete_resume_file(current_user.id, resume.file_name)
    # Applications that used this resume keep their record; their resume_id is cleared
    db.session.delete(resume)
    db.session.commit()
    flash(f"Deleted resume version: {name}.", "info")
    return redirect(url_for("resumes.list_resumes"))
