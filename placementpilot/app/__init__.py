"""
app/__init__.py - The application factory.

create_app() builds and returns a configured Flask app. Using a factory
makes it easy to create separate apps for testing and for production.
"""
import os

from flask import Flask, render_template

from config import Config
from .extensions import csrf, db, login_manager, migrate
from .models import User  # Importing models lets migrations see every table

# Allowed sources for scripts, styles and fonts. Anything else is blocked by the browser.
CONTENT_SECURITY_POLICY = (
    "default-src 'self'; "
    "script-src 'self' https://cdn.jsdelivr.net; "
    "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "img-src 'self' data:; "
    "font-src 'self' https://cdn.jsdelivr.net; "
    "connect-src 'self'; "
    "form-action 'self'; "
    "frame-ancestors 'none'; "
    "base-uri 'self'"
)


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Make sure the upload folder exists (used in Phase 6)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # Connect the extensions to this app
    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        """Flask-Login calls this to find the user for each request."""
        return db.session.get(User, int(user_id))

    # Register blueprints (groups of related routes)
    from .routes.main import main_bp
    from .routes.auth import auth_bp
    from .routes.applications import applications_bp
    from .routes.analytics import analytics_bp
    from .routes.pipeline import pipeline_bp
    from .routes.interviews import interviews_bp
    from .routes.prep import prep_bp
    from .routes.resumes import resumes_bp
    from .routes.account import account_bp
    from .api import api_bp
    from .routes.demo import demo_bp

    for blueprint in (
        main_bp, auth_bp, applications_bp, analytics_bp, pipeline_bp,
        interviews_bp, prep_bp, resumes_bp, account_bp, api_bp, demo_bp,
    ):
        app.register_blueprint(blueprint)

    # The API authenticates with Bearer tokens, not cookies, so CSRF checks do not apply to it
    csrf.exempt(api_bp)

    register_error_handlers(app)
    register_security_headers(app)

    return app


def register_error_handlers(app):
    """Show friendly error pages instead of raw error text (for normal web pages)."""

    @app.errorhandler(404)
    def not_found(error):
        return render_template(
            "errors/error.html", code=404, message="We could not find that page."
        ), 404

    @app.errorhandler(500)
    def server_error(error):
        # Roll back any half-finished database change so the app stays healthy
        db.session.rollback()
        return render_template(
            "errors/error.html", code=500, message="Something went wrong. Please try again."
        ), 500


def register_security_headers(app):
    """Add browser security headers to every response."""

    @app.after_request
    def add_headers(response):
        response.headers.setdefault("Content-Security-Policy", CONTENT_SECURITY_POLICY)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        return response
