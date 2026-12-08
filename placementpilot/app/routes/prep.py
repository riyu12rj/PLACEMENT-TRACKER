"""
routes/prep.py - Preparation tracker: tasks grouped by category, with progress.
"""
from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ..extensions import db
from ..forms import PrepTaskForm
from ..models import PREP_CATEGORIES, PreparationTask, utcnow
from ..utils import get_owned_or_404

prep_bp = Blueprint("prep", __name__, url_prefix="/prep")

PRIORITY_RANK = {"High": 0, "Medium": 1, "Low": 2}


def _percent(part, whole):
    """Percentage to 1 decimal place. Returns 0 when there is nothing to count."""
    return round(part / whole * 100, 1) if whole else 0


def _task_sort_key(task):
    """Pending tasks first, then by priority, then by target date."""
    return (task.is_completed, PRIORITY_RANK.get(task.priority, 1), task.target_date or date.max)


def _copy_form_to_task(form, task):
    task.title = form.title.data.strip()
    task.category = form.category.data
    task.priority = form.priority.data
    task.target_date = form.target_date.data


@prep_bp.route("/")
@login_required
def list_tasks():
    """Show tasks grouped by category, with progress bars."""
    tasks = PreparationTask.query.filter_by(user_id=current_user.id).all()

    groups = []
    for name in PREP_CATEGORIES:
        items = sorted([t for t in tasks if t.category == name], key=_task_sort_key)
        if not items:
            continue
        done = sum(1 for t in items if t.is_completed)
        groups.append({
            "name": name,
            "tasks": items,
            "done": done,
            "total": len(items),
            "percent": _percent(done, len(items)),
        })

    total = len(tasks)
    done_total = sum(1 for t in tasks if t.is_completed)
    return render_template(
        "prep/list.html",
        groups=groups,
        total=total,
        done_total=done_total,
        percent=_percent(done_total, total),
        today=date.today(),
    )


@prep_bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    form = PrepTaskForm()
    if form.validate_on_submit():
        task = PreparationTask(user_id=current_user.id)
        _copy_form_to_task(form, task)
        db.session.add(task)
        db.session.commit()
        flash("Task added.", "success")
        return redirect(url_for("prep.list_tasks"))

    return render_template(
        "prep/form.html",
        form=form,
        heading="Add preparation task",
        cancel_url=url_for("prep.list_tasks"),
    )


@prep_bp.route("/<int:task_id>/edit", methods=["GET", "POST"])
@login_required
def edit(task_id):
    task = get_owned_or_404(PreparationTask, task_id)
    if request.method == "GET":
        form = PrepTaskForm(obj=task)
    else:
        form = PrepTaskForm()

    if form.validate_on_submit():
        _copy_form_to_task(form, task)
        db.session.commit()
        flash("Task updated.", "success")
        return redirect(url_for("prep.list_tasks"))

    return render_template(
        "prep/form.html",
        form=form,
        heading="Edit preparation task",
        cancel_url=url_for("prep.list_tasks"),
    )


@prep_bp.route("/<int:task_id>/toggle", methods=["POST"])
@login_required
def toggle(task_id):
    """Mark a task done, or back to not done."""
    task = get_owned_or_404(PreparationTask, task_id)
    task.is_completed = not task.is_completed
    task.completed_at = utcnow() if task.is_completed else None
    db.session.commit()
    return redirect(url_for("prep.list_tasks"))


@prep_bp.route("/<int:task_id>/delete", methods=["POST"])
@login_required
def delete(task_id):
    task = get_owned_or_404(PreparationTask, task_id)
    title = task.title
    db.session.delete(task)
    db.session.commit()
    flash(f"Deleted task: {title}.", "info")
    return redirect(url_for("prep.list_tasks"))
