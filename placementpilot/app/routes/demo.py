"""
routes/demo.py - One-click "Try the demo" sandbox for visitors such as recruiters.

Each click creates a private guest account pre-filled with sample data and logs
the visitor in. Nobody can log back into a guest account (its password is random),
and guest accounts older than 24 hours are deleted automatically.
"""
import secrets
from datetime import datetime, timedelta, timezone

from flask import Blueprint, flash, redirect, url_for
from flask_login import current_user, login_user, logout_user

from ..extensions import db
from ..models import User
from ..sample_data import add_sample_data

demo_bp = Blueprint("demo", __name__)

GUEST_PREFIX = "guest-"
GUEST_LIFETIME = timedelta(hours=24)


def _delete_expired_guests():
    # Stored datetimes are UTC without a timezone, so compare with a naive UTC cutoff
    cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - GUEST_LIFETIME
    expired = User.query.filter(
        User.email.startswith(GUEST_PREFIX),
        User.created_at < cutoff,
    ).all()
    for user in expired:
        db.session.delete(user)
    if expired:
        db.session.commit()


@demo_bp.route("/demo", methods=["POST"])
def try_demo():
    if current_user.is_authenticated:
        logout_user()   # Start a fresh sandbox rather than reusing the current account

    _delete_expired_guests()

    guest = User(name="Guest visitor", email=f"{GUEST_PREFIX}{secrets.token_hex(8)}@sandbox.local")
    guest.set_password(secrets.token_urlsafe(32))   # Random password nobody knows
    db.session.add(guest)
    db.session.flush()
    add_sample_data(guest)
    db.session.commit()

    login_user(guest)
    flash("Welcome to the demo! Your sandbox is private and is deleted after 24 hours.", "info")
    return redirect(url_for("main.dashboard"))
