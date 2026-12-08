"""
extensions.py - Creates the helper objects (extensions) used by the app.

They are created here WITHOUT an app attached. The app factory in
app/__init__.py connects them to the Flask app. This avoids circular imports.
"""
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect

# Database access (models, queries, sessions)
db = SQLAlchemy()

# Login/logout and "current_user" handling (used in Phase 2)
login_manager = LoginManager()
login_manager.login_view = "auth.login"          # Where to send users who must log in
login_manager.login_message_category = "warning"  # Bootstrap alert colour

# Database schema migrations (flask db init / migrate / upgrade)
migrate = Migrate()

# CSRF protection for every POST form
csrf = CSRFProtect()
