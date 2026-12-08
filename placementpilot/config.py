"""
config.py - Central place for all application settings.

Values come from environment variables (or a .env file in this folder),
so secrets are never hard-coded in the source code.
"""
import os

from dotenv import load_dotenv

# Read the .env file (if it exists) and load its values into os.environ
load_dotenv()

# The absolute path of the folder this file lives in (the project root)
BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    # Used to sign session cookies and CSRF tokens. Change it in your .env file!
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-me")

    # Database location. If DATABASE_URL is not set, we use a local SQLite file.
    # Later you can switch to PostgreSQL by only changing DATABASE_URL.
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL") or (
        "sqlite:///" + os.path.join(BASE_DIR, "placementpilot.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Secure session settings
    SESSION_COOKIE_HTTPONLY = True   # JavaScript cannot read the cookie
    SESSION_COOKIE_SAMESITE = "Lax"  # Helps protect against CSRF attacks
    # Set SESSION_COOKIE_SECURE=true in .env when the site runs over HTTPS
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "false").lower() == "true"
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SECURE = SESSION_COOKIE_SECURE
    REMEMBER_COOKIE_SAMESITE = "Lax"

    # CSRF protection for all forms
    WTF_CSRF_ENABLED = True

    # Resume uploads (Phase 6) go here. Limit file size to 2 MB.
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024
