"""
api.py - REST API under /api/v1.

Conventions
  * Requests and responses are JSON.
  * Every request must send  Authorization: Bearer <your-token>.
    Create tokens on the "API tokens" page in the app.
  * Status codes:
      200 OK             read or update succeeded
      201 Created        new record created (Location header points to it)
      204 No Content     delete succeeded
      400 Bad Request    malformed JSON or bad query parameter
      401 Unauthorized   missing or invalid token
      404 Not Found      record missing, or belongs to another user
      422 Unprocessable  JSON is fine but a field is invalid
  * Errors look like:  {"error": {"code": "...", "message": "...", "details": {...}}}
"""
import hashlib
import secrets
from datetime import date, time
from functools import wraps

from flask import Blueprint, g, jsonify, request, url_for

from .extensions import db
from .models import (
    APPLICATION_STATUSES,
    INTERVIEW_MODES,
    INTERVIEW_STATUSES,
    JOB_CATEGORIES,
    JOB_TYPES,
    PREP_CATEGORIES,
    PRIORITIES,
    ApiToken,
    Application,
    Interview,
    PreparationTask,
    Resume,
    utcnow,
)
from .stats import build_stats

api_bp = Blueprint("api", __name__, url_prefix="/api/v1")

MAX_PER_PAGE = 100


class ApiError(Exception):
    """Raise this anywhere in an API view to return a JSON error."""

    def __init__(self, status, code, message, details=None):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.details = details or {}


@api_bp.errorhandler(ApiError)
def handle_api_error(error):
    body = {"error": {"code": error.code, "message": error.message}}
    if error.details:
        body["error"]["details"] = error.details
    return jsonify(body), error.status


# ---------------------------------------------------------------------------
# Tokens and authentication
# ---------------------------------------------------------------------------

def _hash_token(raw_token):
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def create_api_token(user, name):
    """
    Create a new token. Returns (raw_token, token_row).
    The raw token is shown to the user ONCE and never stored.
    """
    raw_token = "pp_" + secrets.token_urlsafe(32)
    token = ApiToken(user_id=user.id, name=name, token_hash=_hash_token(raw_token))
    db.session.add(token)
    db.session.commit()
    return raw_token, token


def api_login_required(view):
    """Allow the request only if it carries a valid Bearer token."""

    @wraps(view)
    def wrapper(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            raise ApiError(
                401, "unauthorized",
                "Send your API token in the header: Authorization: Bearer <token>",
            )
        raw_token = header[len("Bearer "):].strip()
        token = ApiToken.query.filter_by(token_hash=_hash_token(raw_token)).first()
        if token is None:
            raise ApiError(401, "unauthorized", "The API token is invalid or has been revoked.")

        token.last_used_at = utcnow()
        db.session.commit()
        g.api_user = token.user
        return view(*args, **kwargs)

    return wrapper


# ---------------------------------------------------------------------------
# Ownership, parsing and validation helpers
# ---------------------------------------------------------------------------

def _owned(model, record_id):
    """Return the record if it belongs to the API user, otherwise 404."""
    record = db.session.get(model, record_id)
    if record is None or record.user_id != g.api_user.id:
        raise ApiError(404, "not_found", f"No {model.__name__} with id {record_id} was found.")
    return record


def _json_body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError(
            400, "bad_request",
            "Send a JSON object in the body with the header Content-Type: application/json.",
        )
    return data


def _coerce(kind, options, value):
    """Check one value against its kind. Returns the cleaned value or raises ValueError."""
    if kind in ("str", "text"):
        if not isinstance(value, str):
            raise ValueError("Must be text.")
        value = value.strip()
        if options and len(value) > options:
            raise ValueError(f"Must be {options} characters or fewer.")
        return value
    if kind == "choice":
        if not isinstance(value, str) or value not in options:
            raise ValueError("Must be one of: " + ", ".join(options) + ".")
        return value
    if kind == "bool":
        if not isinstance(value, bool):
            raise ValueError("Must be true or false.")
        return value
    if kind == "int":
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise ValueError("Must be a positive whole number.")
        return value
    if kind == "date":
        try:
            return date.fromisoformat(str(value))
        except ValueError:
            raise ValueError("Use the format YYYY-MM-DD.")
    if kind == "time":
        try:
            return time.fromisoformat(str(value))
        except ValueError:
            raise ValueError("Use the format HH:MM.")
    if kind == "url":
        if not isinstance(value, str) or not value.strip().startswith(("http://", "https://")):
            raise ValueError("Must start with http:// or https://.")
        value = value.strip()
        if len(value) > options:
            raise ValueError(f"Must be {options} characters or fewer.")
        return value
    raise ValueError("Unsupported field type.")


def clean_payload(data, schema, partial=False):
    """
    Validate a JSON object against a schema.
    schema: {field: (kind, options, required)}
    partial=True is used for PATCH, where missing fields are simply left unchanged.
    """
    errors = {}
    clean = {}

    unknown = sorted(set(data) - set(schema))
    if unknown:
        errors["_unknown_fields"] = "Not allowed here: " + ", ".join(unknown)

    for field, (kind, options, required) in schema.items():
        if field not in data:
            if required and not partial:
                errors[field] = "This field is required."
            continue

        value = data[field]
        if value is None or (isinstance(value, str) and value.strip() == ""):
            if required:
                errors[field] = "This field cannot be empty."
            else:
                clean[field] = None   # Optional fields can be cleared with null or ""
            continue

        try:
            clean[field] = _coerce(kind, options, value)
        except ValueError as problem:
            errors[field] = str(problem)

    if errors:
        raise ApiError(422, "validation_error", "Some fields are invalid.", errors)
    return clean


def _check_owned_reference(clean, field, model, label):
    """A linked record (resume or application) must also belong to this user."""
    value = clean.get(field)
    if value is None:
        return
    record = db.session.get(model, value)
    if record is None or record.user_id != g.api_user.id:
        raise ApiError(
            422, "validation_error", "Some fields are invalid.",
            {field: f"No {label} with this id belongs to you."},
        )


def _apply(obj, clean):
    for field, value in clean.items():
        setattr(obj, field, value)


def _int_arg(name, default, minimum=1):
    raw = request.args.get(name)
    if raw is None:
        return default
    try:
        value = int(raw)
    except ValueError:
        raise ApiError(400, "bad_request", f"The query parameter '{name}' must be a whole number.")
    if value < minimum:
        raise ApiError(400, "bad_request", f"The query parameter '{name}' must be at least {minimum}.")
    return value


def _paginate(query, serialize):
    """Return one page of results plus totals. Use ?page=2&per_page=20."""
    page = _int_arg("page", 1)
    per_page = min(_int_arg("per_page", 20), MAX_PER_PAGE)
    total = query.count()
    items = query.offset((page - 1) * per_page).limit(per_page).all()
    return jsonify({
        "items": [serialize(item) for item in items],
        "page": page,
        "per_page": per_page,
        "total": total,
    })


def _created(location, body):
    response = jsonify(body)
    response.status_code = 201
    response.headers["Location"] = location
    return response


def _iso(value):
    return value.isoformat() if value else None


# ---------------------------------------------------------------------------
# Schemas: field -> (kind, options, required)
# ---------------------------------------------------------------------------

APPLICATION_SCHEMA = {
    "company_name": ("str", 120, True),
    "job_role": ("str", 120, True),
    "job_category": ("choice", JOB_CATEGORIES, True),
    "job_type": ("choice", JOB_TYPES, True),
    "job_location": ("str", 120, False),
    "job_url": ("url", 500, False),
    "job_description": ("text", None, False),
    "application_date": ("date", None, False),
    "deadline": ("date", None, False),
    "status": ("choice", APPLICATION_STATUSES, True),
    "notes": ("text", None, False),
    "resume_id": ("int", None, False),
}

INTERVIEW_SCHEMA = {
    "application_id": ("int", None, False),
    "company_name": ("str", 120, True),
    "job_role": ("str", 120, True),
    "round_name": ("str", 80, True),
    "interview_date": ("date", None, True),
    "interview_time": ("time", None, False),
    "mode": ("choice", INTERVIEW_MODES, True),
    "meeting_link": ("str", 500, False),
    "status": ("choice", INTERVIEW_STATUSES, True),
    "preparation_notes": ("text", None, False),
    "feedback": ("text", None, False),
}

PREP_SCHEMA = {
    "title": ("str", 150, True),
    "category": ("choice", PREP_CATEGORIES, True),
    "priority": ("choice", PRIORITIES, True),
    "target_date": ("date", None, False),
    "is_completed": ("bool", None, False),
}


# ---------------------------------------------------------------------------
# Serialisers: model -> JSON-ready dict
# ---------------------------------------------------------------------------

def application_to_dict(a):
    return {
        "id": a.id,
        "company_name": a.company_name,
        "job_role": a.job_role,
        "job_category": a.job_category,
        "job_type": a.job_type,
        "job_location": a.job_location,
        "job_url": a.job_url,
        "job_description": a.job_description,
        "application_date": _iso(a.application_date),
        "deadline": _iso(a.deadline),
        "status": a.status,
        "notes": a.notes,
        "resume_id": a.resume_id,
        "created_at": a.created_at.isoformat(),
    }


def interview_to_dict(i):
    return {
        "id": i.id,
        "application_id": i.application_id,
        "company_name": i.company_name,
        "job_role": i.job_role,
        "round_name": i.round_name,
        "interview_date": _iso(i.interview_date),
        "interview_time": i.interview_time.strftime("%H:%M") if i.interview_time else None,
        "mode": i.mode,
        "meeting_link": i.meeting_link,
        "status": i.status,
        "preparation_notes": i.preparation_notes,
        "feedback": i.feedback,
        "created_at": i.created_at.isoformat(),
    }


def prep_to_dict(t):
    return {
        "id": t.id,
        "title": t.title,
        "category": t.category,
        "priority": t.priority,
        "target_date": _iso(t.target_date),
        "is_completed": t.is_completed,
        "completed_at": t.completed_at.isoformat() if t.completed_at else None,
        "created_at": t.created_at.isoformat(),
    }


# ---------------------------------------------------------------------------
# Applications
# ---------------------------------------------------------------------------

@api_bp.route("/applications", methods=["GET"])
@api_login_required
def list_applications():
    """Filters: status, category, q (company or role). Paginated."""
    query = Application.query.filter_by(user_id=g.api_user.id)

    status = request.args.get("status")
    if status:
        if status not in APPLICATION_STATUSES:
            raise ApiError(400, "bad_request", "Unknown status filter.")
        query = query.filter(Application.status == status)

    category = request.args.get("category")
    if category:
        if category not in JOB_CATEGORIES:
            raise ApiError(400, "bad_request", "Unknown category filter.")
        query = query.filter(Application.job_category == category)

    search = request.args.get("q", "").strip()
    if search:
        pattern = f"%{search}%"
        query = query.filter(
            Application.company_name.ilike(pattern) | Application.job_role.ilike(pattern)
        )

    query = query.order_by(Application.application_date.desc(), Application.id.desc())
    return _paginate(query, application_to_dict)


@api_bp.route("/applications", methods=["POST"])
@api_login_required
def create_application():
    clean = clean_payload(_json_body(), APPLICATION_SCHEMA)
    _check_owned_reference(clean, "resume_id", Resume, "resume")

    application = Application(user_id=g.api_user.id)
    _apply(application, clean)
    db.session.add(application)
    db.session.commit()
    return _created(url_for("api.get_application", app_id=application.id),
                    application_to_dict(application))


@api_bp.route("/applications/<int:app_id>", methods=["GET"])
@api_login_required
def get_application(app_id):
    return jsonify(application_to_dict(_owned(Application, app_id)))


@api_bp.route("/applications/<int:app_id>", methods=["PATCH"])
@api_login_required
def update_application(app_id):
    """Partial update: send only the fields you want to change."""
    application = _owned(Application, app_id)
    clean = clean_payload(_json_body(), APPLICATION_SCHEMA, partial=True)
    _check_owned_reference(clean, "resume_id", Resume, "resume")
    _apply(application, clean)
    db.session.commit()
    return jsonify(application_to_dict(application))


@api_bp.route("/applications/<int:app_id>", methods=["DELETE"])
@api_login_required
def delete_application(app_id):
    db.session.delete(_owned(Application, app_id))
    db.session.commit()
    return "", 204


# ---------------------------------------------------------------------------
# Interviews
# ---------------------------------------------------------------------------

@api_bp.route("/interviews", methods=["GET"])
@api_login_required
def list_interviews():
    """Filters: status, upcoming=1 (scheduled and today or later). Paginated."""
    query = Interview.query.filter_by(user_id=g.api_user.id)

    status = request.args.get("status")
    if status:
        if status not in INTERVIEW_STATUSES:
            raise ApiError(400, "bad_request", "Unknown status filter.")
        query = query.filter(Interview.status == status)

    if request.args.get("upcoming") == "1":
        query = query.filter(
            Interview.status == "Scheduled", Interview.interview_date >= date.today()
        )

    query = query.order_by(Interview.interview_date.asc(), Interview.interview_time.asc())
    return _paginate(query, interview_to_dict)


@api_bp.route("/interviews", methods=["POST"])
@api_login_required
def create_interview():
    clean = clean_payload(_json_body(), INTERVIEW_SCHEMA)
    _check_owned_reference(clean, "application_id", Application, "application")

    interview = Interview(user_id=g.api_user.id)
    _apply(interview, clean)
    db.session.add(interview)
    db.session.commit()
    return _created(url_for("api.get_interview", interview_id=interview.id),
                    interview_to_dict(interview))


@api_bp.route("/interviews/<int:interview_id>", methods=["GET"])
@api_login_required
def get_interview(interview_id):
    return jsonify(interview_to_dict(_owned(Interview, interview_id)))


@api_bp.route("/interviews/<int:interview_id>", methods=["PATCH"])
@api_login_required
def update_interview(interview_id):
    interview = _owned(Interview, interview_id)
    clean = clean_payload(_json_body(), INTERVIEW_SCHEMA, partial=True)
    _check_owned_reference(clean, "application_id", Application, "application")
    _apply(interview, clean)
    db.session.commit()
    return jsonify(interview_to_dict(interview))


@api_bp.route("/interviews/<int:interview_id>", methods=["DELETE"])
@api_login_required
def delete_interview(interview_id):
    db.session.delete(_owned(Interview, interview_id))
    db.session.commit()
    return "", 204


# ---------------------------------------------------------------------------
# Preparation tasks
# ---------------------------------------------------------------------------

@api_bp.route("/prep-tasks", methods=["GET"])
@api_login_required
def list_prep_tasks():
    """Filters: category, completed=true|false. Paginated."""
    query = PreparationTask.query.filter_by(user_id=g.api_user.id)

    category = request.args.get("category")
    if category:
        if category not in PREP_CATEGORIES:
            raise ApiError(400, "bad_request", "Unknown category filter.")
        query = query.filter(PreparationTask.category == category)

    completed = request.args.get("completed")
    if completed in ("true", "false"):
        query = query.filter(PreparationTask.is_completed == (completed == "true"))

    query = query.order_by(PreparationTask.is_completed.asc(), PreparationTask.id.asc())
    return _paginate(query, prep_to_dict)


@api_bp.route("/prep-tasks", methods=["POST"])
@api_login_required
def create_prep_task():
    clean = clean_payload(_json_body(), PREP_SCHEMA)
    task = PreparationTask(user_id=g.api_user.id)
    _apply(task, clean)
    if task.is_completed:
        task.completed_at = utcnow()
    db.session.add(task)
    db.session.commit()
    return _created(url_for("api.get_prep_task", task_id=task.id), prep_to_dict(task))


@api_bp.route("/prep-tasks/<int:task_id>", methods=["GET"])
@api_login_required
def get_prep_task(task_id):
    return jsonify(prep_to_dict(_owned(PreparationTask, task_id)))


@api_bp.route("/prep-tasks/<int:task_id>", methods=["PATCH"])
@api_login_required
def update_prep_task(task_id):
    task = _owned(PreparationTask, task_id)
    clean = clean_payload(_json_body(), PREP_SCHEMA, partial=True)
    _apply(task, clean)
    if "is_completed" in clean:
        task.completed_at = utcnow() if task.is_completed else None
    db.session.commit()
    return jsonify(prep_to_dict(task))


@api_bp.route("/prep-tasks/<int:task_id>", methods=["DELETE"])
@api_login_required
def delete_prep_task(task_id):
    db.session.delete(_owned(PreparationTask, task_id))
    db.session.commit()
    return "", 204


# ---------------------------------------------------------------------------
# Dashboard statistics
# ---------------------------------------------------------------------------

STAT_KEYS = [
    "total", "offers", "rejected", "interview_total", "interviews_scheduled",
    "upcoming_count", "reached_interview", "success_rate", "interview_rate",
    "conversion_rate", "prep_total", "prep_done", "prep_percent",
]


@api_bp.route("/stats", methods=["GET"])
@api_login_required
def dashboard_stats():
    """The same numbers the dashboard shows, as JSON."""
    stats = build_stats(g.api_user.id)
    body = {key: stats[key] for key in STAT_KEYS}
    body["top_categories"] = [
        {"category": category, "count": count} for category, count in stats["top_categories"]
    ]
    return jsonify(body)
