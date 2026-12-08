"""
seed.py - Creates the permanent demo account with sample data.

Usage (from the placementpilot folder, with the virtual environment active):
    python seed.py            create the demo account (safe to run repeatedly)
    python seed.py --remove   delete the demo account and everything in it

Demo login:  demo@example.com  /  demo-password-123
"""
import sys

from app import create_app
from app.extensions import db
from app.models import User
from app.sample_data import add_sample_data

DEMO_EMAIL = "demo@example.com"
DEMO_PASSWORD = "demo-password-123"
DEMO_NAME = "Demo Student (sample data)"
OLD_DEMO_EMAILS = ["demo@placementpilot.test"]   # earlier version, rejected by the login form


def remove_demo_data():
    removed = 0
    for email in [DEMO_EMAIL] + OLD_DEMO_EMAILS:
        user = User.query.filter_by(email=email).first()
        if user:
            db.session.delete(user)   # Cascades to all of the demo account's records
            removed += 1
    db.session.commit()
    print("Demo account(s) removed." if removed else "No demo data found.")


def create_demo_data():
    if User.query.filter_by(email=DEMO_EMAIL).first():
        print("Demo account already exists. Nothing to do.")
        return

    user = User(name=DEMO_NAME, email=DEMO_EMAIL)
    user.set_password(DEMO_PASSWORD)
    db.session.add(user)
    db.session.flush()
    add_sample_data(user)
    db.session.commit()
    print("Demo account created.")
    print(f"  Login:    {DEMO_EMAIL}")
    print(f"  Password: {DEMO_PASSWORD}")


if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        db.create_all()   # Safety net: no-op if the tables already exist
        if "--remove" in sys.argv:
            remove_demo_data()
        else:
            create_demo_data()
