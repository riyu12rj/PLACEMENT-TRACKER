"""
routes/auth.py - Registration, login and logout.
"""
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from ..extensions import db
from ..forms import LoginForm, RegisterForm
from ..models import User

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


def _is_safe_next(target):
    """
    Only allow redirects to pages inside this site.
    This blocks 'open redirect' attacks like ?next=https://evil.com
    """
    return bool(target) and target.startswith("/") and not target.startswith("//")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    form = RegisterForm()
    if form.validate_on_submit():  # True only for a POST that passes all checks
        user = User(name=form.name.data.strip(), email=form.email.data)
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash("Your account is ready. Please log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()

        # Use the same message for "no such user" and "wrong password"
        # so attackers cannot discover which emails are registered.
        if user and user.check_password(form.password.data):
            login_user(user, remember=form.remember.data)
            flash(f"Welcome back, {user.name}!", "success")

            next_page = request.args.get("next")
            if not _is_safe_next(next_page):
                next_page = url_for("main.dashboard")
            return redirect(next_page)

        flash("Invalid email or password.", "danger")

    return render_template("auth/login.html", form=form)


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    """Logout uses POST (not GET) so that a link on another site cannot log users out."""
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))
