"""
utils.py - Small helper functions shared across routes.
"""
from flask import abort
from flask_login import current_user

from .extensions import db


def get_owned_or_404(model, record_id):
    """
    Load a record by id, but only if it belongs to the logged-in user.

    If the record does not exist OR belongs to someone else, we return 404.
    Using the same response for both stops people from guessing other users' ids.
    """
    record = db.session.get(model, record_id)
    if record is None or record.user_id != current_user.id:
        abort(404)
    return record
