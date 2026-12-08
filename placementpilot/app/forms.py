"""
forms.py - Form definitions with server-side validation (Flask-WTF).

The browser can be bypassed, so every rule is checked again on the server.
Flask-WTF also adds a hidden CSRF token to each form automatically.
"""
from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField
from wtforms import (
    BooleanField, DateField, PasswordField, SelectField,
    StringField, SubmitField, TextAreaField, TimeField,
)
from wtforms.validators import DataRequired, Email, EqualTo, Length, Optional, URL, ValidationError

from .models import (
    APPLICATION_STATUSES, INTERVIEW_MODES, INTERVIEW_STATUSES,
    JOB_CATEGORIES, JOB_TYPES, PREP_CATEGORIES, PRIORITIES, User,
)


def normalise_email(value):
    """Remove spaces and lower-case the email so 'Ana@X.com ' matches 'ana@x.com'."""
    return value.strip().lower() if value else value


class RegisterForm(FlaskForm):
    name = StringField("Full name", validators=[DataRequired(), Length(min=2, max=100)])
    email = StringField(
        "Email",
        filters=[normalise_email],
        validators=[DataRequired(), Email(), Length(max=120)],
    )
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8, max=128)])
    confirm_password = PasswordField(
        "Confirm password",
        validators=[DataRequired(), EqualTo("password", message="Passwords must match.")],
    )
    submit = SubmitField("Create account")

    def validate_email(self, field):
        """Custom check: the email must not already be registered."""
        if User.query.filter_by(email=field.data).first():
            raise ValidationError("An account with this email already exists.")


class LoginForm(FlaskForm):
    email = StringField("Email", filters=[normalise_email], validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired()])
    remember = BooleanField("Keep me logged in")
    submit = SubmitField("Log in")


class ApplicationForm(FlaskForm):
    """Used for both adding and editing an application."""
    company_name = StringField("Company name", validators=[DataRequired(), Length(max=120)])
    job_role = StringField("Job role", validators=[DataRequired(), Length(max=120)])
    job_category = SelectField(
        "Job category",
        choices=[(c, c) for c in JOB_CATEGORIES],
        validators=[DataRequired()],
    )
    job_type = SelectField("Job type", choices=[(t, t) for t in JOB_TYPES], validators=[DataRequired()])
    job_location = StringField("Location", validators=[Optional(), Length(max=120)])
    job_url = StringField(
        "Job posting URL",
        validators=[Optional(), URL(require_tld=True), Length(max=500)],
    )
    job_description = TextAreaField("Job description", validators=[Optional()])
    application_date = DateField(
        "Application date", validators=[Optional()], render_kw={"type": "date"}
    )
    deadline = DateField("Deadline", validators=[Optional()], render_kw={"type": "date"})
    # coerce=int turns the chosen value into a number. 0 means "no resume selected".
    resume_id = SelectField("Resume version used", coerce=int, validators=[Optional()], default=0)
    status = SelectField(
        "Status",
        choices=[(s, s) for s in APPLICATION_STATUSES],
        validators=[DataRequired()],
    )
    notes = TextAreaField("Notes", validators=[Optional()])
    submit = SubmitField("Save application")

    def validate(self, extra_validators=None):
        """Run the normal checks, then one extra rule that compares two fields."""
        if not super().validate(extra_validators=extra_validators):
            return False
        if (
            self.deadline.data
            and self.application_date.data
            and self.deadline.data < self.application_date.data
        ):
            self.deadline.errors.append("The deadline cannot be before the application date.")
            return False
        return True


class InterviewForm(FlaskForm):
    """Used for both adding and editing an interview."""
    application_id = SelectField(
        "Linked application", coerce=int, validators=[Optional()], default=0
    )
    company_name = StringField("Company name", validators=[DataRequired(), Length(max=120)])
    job_role = StringField("Job role", validators=[DataRequired(), Length(max=120)])
    round_name = StringField("Round", validators=[DataRequired(), Length(max=80)], default="Round 1")
    interview_date = DateField("Interview date", validators=[DataRequired()], render_kw={"type": "date"})
    interview_time = TimeField("Interview time", validators=[Optional()], render_kw={"type": "time"})
    mode = SelectField("Mode", choices=[(m, m) for m in INTERVIEW_MODES], validators=[DataRequired()])
    meeting_link = StringField("Meeting link or location", validators=[Optional(), Length(max=500)])
    status = SelectField(
        "Status", choices=[(s, s) for s in INTERVIEW_STATUSES], validators=[DataRequired()]
    )
    preparation_notes = TextAreaField("Preparation notes", validators=[Optional()])
    feedback = TextAreaField("Feedback", validators=[Optional()])
    submit = SubmitField("Save interview")


class PrepTaskForm(FlaskForm):
    """A single preparation task."""
    title = StringField("Task", validators=[DataRequired(), Length(max=150)])
    category = SelectField(
        "Category", choices=[(c, c) for c in PREP_CATEGORIES], validators=[DataRequired()]
    )
    priority = SelectField(
        "Priority", choices=[(p, p) for p in PRIORITIES], validators=[DataRequired()], default="Medium"
    )
    target_date = DateField("Target date", validators=[Optional()], render_kw={"type": "date"})
    submit = SubmitField("Save task")


class ResumeForm(FlaskForm):
    """A named resume version, with an optional PDF or DOCX file."""
    name = StringField(
        "Resume name",
        validators=[DataRequired(), Length(max=100)],
        render_kw={"placeholder": "e.g. Python Developer v2"},
    )
    skills_highlighted = TextAreaField(
        "Skills highlighted in this version",
        validators=[Optional()],
        render_kw={"placeholder": "e.g. Python, Flask, SQL, Git"},
    )
    resume_file = FileField(
        "Resume file (PDF or DOCX, up to 2 MB)",
        validators=[FileAllowed(["pdf", "docx"], "Only PDF or DOCX files are allowed.")],
    )
    submit = SubmitField("Save resume")


class ApiTokenForm(FlaskForm):
    """Name a new API token, e.g. 'Postman' or 'Local script'."""
    name = StringField("Token name", validators=[DataRequired(), Length(max=60)],
                       render_kw={"placeholder": "e.g. Postman"})
    submit = SubmitField("Create token")
