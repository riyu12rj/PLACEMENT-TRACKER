"""
routes/main.py - Public home page and the logged-in dashboard.
"""
from flask import Blueprint, render_template
from flask_login import current_user, login_required

from ..stats import build_stats

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    """Public home page."""
    return render_template("index.html")


@main_bp.route("/dashboard")
@login_required
def dashboard():
    """Summary cards, charts and recent activity for the logged-in user."""
    stats = build_stats(current_user.id)
    return render_template("dashboard.html", stats=stats, chart=stats["chart"])
