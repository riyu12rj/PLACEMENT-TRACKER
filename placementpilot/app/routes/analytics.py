"""
routes/analytics.py - Detailed analytics page with formulas explained.
"""
from flask import Blueprint, render_template
from flask_login import current_user, login_required

from ..stats import build_stats

analytics_bp = Blueprint("analytics", __name__, url_prefix="/analytics")


@analytics_bp.route("/")
@login_required
def overview():
    """Analytics page: trends, conversion rates and company breakdown."""
    stats = build_stats(current_user.id)
    return render_template("analytics.html", stats=stats, chart=stats["chart"])
