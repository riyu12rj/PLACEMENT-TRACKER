"""
routes/pipeline.py - Kanban board for application stages.

The board shows six columns. Each column maps to one or more statuses:
  Interested, Applied, Assessment (Online Assessment + Shortlisted),
  Interview, Offer, Rejected (Rejected + Withdrawn).
Dragging a card to a column saves the column's main status.
"""
from flask import Blueprint, jsonify, render_template, request
from flask_login import current_user, login_required

from ..extensions import db
from ..models import APPLICATION_STATUSES, Application
from ..utils import get_owned_or_404

pipeline_bp = Blueprint("pipeline", __name__, url_prefix="/pipeline")

# (column title, status saved when a card is dropped here, statuses shown in this column)
PIPELINE_COLUMNS = [
    ("Interested", "Interested", ["Interested"]),
    ("Applied", "Applied", ["Applied"]),
    ("Assessment", "Online Assessment", ["Online Assessment", "Shortlisted"]),
    ("Interview", "Interview", ["Interview"]),
    ("Offer", "Offer", ["Offer"]),
    ("Rejected", "Rejected", ["Rejected", "Withdrawn"]),
]


@pipeline_bp.route("/")
@login_required
def board():
    """Render the Kanban board with the user's applications sorted into columns."""
    apps = (
        Application.query.filter_by(user_id=current_user.id)
        .order_by(Application.application_date.desc(), Application.id.desc())
        .all()
    )
    columns = [
        {
            "title": title,
            "target": target,
            "statuses": statuses,
            "apps": [a for a in apps if a.status in statuses],
        }
        for title, target, statuses in PIPELINE_COLUMNS
    ]
    return render_template(
        "pipeline/board.html",
        columns=columns,
        all_statuses=APPLICATION_STATUSES,
    )


@pipeline_bp.route("/<int:app_id>/move", methods=["POST"])
@login_required
def move(app_id):
    """
    Save a new status for one application. Called by pipeline.js with JSON:
        {"status": "Interview"}
    Returns JSON so the page can update without reloading.
    """
    application = get_owned_or_404(Application, app_id)
    payload = request.get_json(silent=True) or {}
    new_status = payload.get("status")

    if new_status not in APPLICATION_STATUSES:
        return jsonify({"ok": False, "error": "That status is not recognised."}), 400

    application.status = new_status
    db.session.commit()
    return jsonify({"ok": True, "status": new_status})
