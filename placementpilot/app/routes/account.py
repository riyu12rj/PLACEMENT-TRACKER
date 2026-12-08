"""
routes/account.py - Account pages: create and revoke API tokens.
"""
from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from ..api import create_api_token
from ..extensions import db
from ..forms import ApiTokenForm
from ..models import ApiToken
from ..utils import get_owned_or_404

account_bp = Blueprint("account", __name__, url_prefix="/account")

MAX_TOKENS_PER_USER = 10


@account_bp.route("/api-tokens", methods=["GET", "POST"])
@login_required
def api_tokens():
    form = ApiTokenForm()
    new_token = None

    if form.validate_on_submit():
        existing = ApiToken.query.filter_by(user_id=current_user.id).count()
        if existing >= MAX_TOKENS_PER_USER:
            flash(f"You can have at most {MAX_TOKENS_PER_USER} tokens. Revoke one first.", "warning")
        else:
            # The raw token is shown once, directly in this response, and never stored
            new_token, _ = create_api_token(current_user, form.name.data.strip())
            form = ApiTokenForm(formdata=None)   # clear the form after success

    tokens = (
        ApiToken.query.filter_by(user_id=current_user.id)
        .order_by(ApiToken.created_at.desc())
        .all()
    )
    return render_template("account/tokens.html", form=form, tokens=tokens, new_token=new_token)


@account_bp.route("/api-tokens/<int:token_id>/revoke", methods=["POST"])
@login_required
def revoke_token(token_id):
    token = get_owned_or_404(ApiToken, token_id)
    name = token.name
    db.session.delete(token)
    db.session.commit()
    flash(f"Revoked token: {name}. Any app using it will stop working.", "info")
    return redirect(url_for("account.api_tokens"))
