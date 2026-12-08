"""
models.py - Database tables written as Python classes (SQLAlchemy ORM).

Each class is one table. Each db.Column() is one column in that table.
Every personal record has a user_id, so users only ever see their own data.
"""
from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db

# ---- Shared choices (used by forms, filters and charts) ----
JOB_CATEGORIES = ["Product", "Program", "Software Development", "Data", "Other"]
JOB_TYPES = ["Internship", "Full-time"]
APPLICATION_STATUSES = [
    "Interested", "Applied", "Online Assessment", "Shortlisted",
    "Interview", "Offer", "Rejected", "Withdrawn",
]
INTERVIEW_STATUSES = ["Scheduled", "Completed", "Cancelled"]
INTERVIEW_MODES = ["Online", "Offline"]
PRIORITIES = ["Low", "Medium", "High"]
PREP_CATEGORIES = [
    "Python Programming", "SQL", "Data Structures and Algorithms",
    "Object-Oriented Programming", "Flask and Backend Development", "REST APIs",
    "Product Management", "Problem Solving", "Aptitude", "Communication Skills",
]


def utcnow():
    """Current time in UTC. Used as the default for 'created_at' columns."""
    return datetime.now(timezone.utc)


class User(UserMixin, db.Model):
    """A person who uses PlacementPilot. UserMixin adds the methods Flask-Login needs."""
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    # We never store the real password, only a scrambled "hash" of it
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    # Deleting a user also deletes all of their records
    applications = db.relationship("Application", backref="owner", lazy=True, cascade="all, delete-orphan")
    interviews = db.relationship("Interview", backref="owner", lazy=True, cascade="all, delete-orphan")
    preparation_tasks = db.relationship("PreparationTask", backref="owner", lazy=True, cascade="all, delete-orphan")
    resumes = db.relationship("Resume", backref="owner", lazy=True, cascade="all, delete-orphan")

    def set_password(self, password):
        """Hash the password before saving it."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Return True if the typed password matches the stored hash."""
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<User {self.email}>"


class Resume(db.Model):
    """A named resume version, e.g. 'Python Dev v2'."""
    __tablename__ = "resumes"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False)
    skills_highlighted = db.Column(db.Text)
    file_name = db.Column(db.String(255))   # Used for uploads in Phase 6
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    # Applications that used this resume. If the resume is deleted, they keep
    # their record but resume_id is cleared (see Application.resume_id).
    applications = db.relationship("Application", backref="resume", lazy=True)


class Application(db.Model):
    """One job or internship application."""
    __tablename__ = "applications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    resume_id = db.Column(db.Integer, db.ForeignKey("resumes.id", ondelete="SET NULL"), nullable=True)

    company_name = db.Column(db.String(120), nullable=False)
    job_role = db.Column(db.String(120), nullable=False)
    job_category = db.Column(db.String(50), nullable=False, default="Other")
    job_description = db.Column(db.Text)
    job_location = db.Column(db.String(120))
    job_type = db.Column(db.String(20), nullable=False, default="Internship")
    application_date = db.Column(db.Date)
    deadline = db.Column(db.Date)
    job_url = db.Column(db.String(500))
    status = db.Column(db.String(30), nullable=False, default="Applied", index=True)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    # Interviews linked to this application. Deleting the application keeps the interview.
    interviews = db.relationship("Interview", backref="application", lazy=True)

    def __repr__(self):
        return f"<Application {self.company_name} - {self.job_role}>"


class Interview(db.Model):
    """An interview round, linked to an application when possible."""
    __tablename__ = "interviews"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    application_id = db.Column(db.Integer, db.ForeignKey("applications.id", ondelete="SET NULL"), nullable=True)

    company_name = db.Column(db.String(120), nullable=False)
    job_role = db.Column(db.String(120), nullable=False)
    round_name = db.Column(db.String(80), nullable=False, default="Round 1")
    interview_date = db.Column(db.Date, nullable=False)
    interview_time = db.Column(db.Time)
    mode = db.Column(db.String(20), nullable=False, default="Online")
    meeting_link = db.Column(db.String(500))     # Meeting link or office location
    status = db.Column(db.String(20), nullable=False, default="Scheduled")
    preparation_notes = db.Column(db.Text)
    feedback = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)


class PreparationTask(db.Model):
    """One preparation item, e.g. 'Practise 20 SQL joins'."""
    __tablename__ = "preparation_tasks"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    title = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(60), nullable=False, default="Problem Solving")
    priority = db.Column(db.String(10), nullable=False, default="Medium")
    target_date = db.Column(db.Date)
    is_completed = db.Column(db.Boolean, nullable=False, default=False)
    completed_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)


class ApiToken(db.Model):
    """
    A personal API token. Only a SHA-256 hash is stored, never the token itself,
    so a database leak cannot be used to call the API.
    """
    __tablename__ = "api_tokens"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    name = db.Column(db.String(60), nullable=False)
    token_hash = db.Column(db.String(64), unique=True, nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    last_used_at = db.Column(db.DateTime)

    user = db.relationship(
        "User",
        backref=db.backref("api_tokens", lazy=True, cascade="all, delete-orphan"),
    )
