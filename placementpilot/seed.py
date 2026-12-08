"""
seed.py - Creates clearly marked DEMO data so you can explore the app.

Usage (from the placementpilot folder, with the virtual environment active):
    python seed.py            create the demo account and sample records
    python seed.py --remove   delete the demo account and everything in it

Demo login:  demo@example.com  /  demo-password-123

All companies are fictional. Every record is created for the demo account only.
"""
import sys
from datetime import date, datetime, time, timedelta, timezone

from app import create_app
from app.extensions import db
from app.models import Application, Interview, PreparationTask, Resume, User

DEMO_EMAIL = "demo@example.com"
OLD_DEMO_EMAILS = ["demo@placementpilot.test"]   # earlier version, rejected by the login form
DEMO_PASSWORD = "demo-password-123"
DEMO_NAME = "Demo Student (sample data)"
DEMO_NOTE = "DEMO DATA: sample record created by seed.py"

# (company, role, category, type, status, days ago applied or None, resume index or None)
APPLICATIONS = [
    ("Sample Tech Co", "Python Developer Intern", "Software Development", "Internship", "Offer", 40, 0),
    ("Demo Analytics Ltd", "Data Analyst Intern", "Data", "Internship", "Interview", 30, 0),
    ("Example Systems", "Associate Product Manager Intern", "Product", "Internship", "Online Assessment", 25, 1),
    ("Placeholder Labs", "Program Associate Intern", "Program", "Internship", "Shortlisted", 20, 1),
    ("Mock Product Studio", "Product Intern", "Product", "Internship", "Applied", 15, 1),
    ("Fictional Retail Inc", "Junior Python Developer", "Software Development", "Full-time", "Rejected", 35, 0),
    ("Sandbox Software", "Backend Intern", "Software Development", "Internship", "Interview", 12, 0),
    ("Test Fintech Pvt", "Program Coordinator Intern", "Program", "Internship", "Applied", 8, None),
    ("Illustrative Health", "Product Management Intern", "Product", "Internship", "Interested", None, None),
    ("Dummy Logistics", "SQL Developer Intern", "Data", "Internship", "Withdrawn", 22, None),
]

# (company, role, round, days from today, time, mode, status, application index or None, feedback)
INTERVIEWS = [
    ("Demo Analytics Ltd", "Data Analyst Intern", "Round 1", 3, time(11, 0), "Online", "Scheduled", 1, None),
    ("Sandbox Software", "Backend Intern", "Round 2", 6, time(15, 30), "Online", "Scheduled", 6, None),
    ("Sample Tech Co", "Python Developer Intern", "Technical round", -10, time(10, 0), "Online", "Completed", 0,
     "DEMO DATA: sample feedback. Strong on problem solving, practise system design."),
    ("Placeholder Labs", "Program Associate Intern", "HR round", -2, time(14, 0), "Offline", "Scheduled", 3, None),
    ("Fictional Retail Inc", "Junior Python Developer", "Round 1", -20, time(12, 0), "Online", "Cancelled", 5, None),
]

# (title, category, priority, days from today or None, completed)
PREP_TASKS = [
    ("Solve 20 SQL join problems", "SQL", "High", 7, False),
    ("Revise inheritance and polymorphism", "Object-Oriented Programming", "Medium", 10, True),
    ("Build a small Flask CRUD app", "Flask and Backend Development", "High", 14, False),
    ("Practise two data structure problems a day", "Data Structures and Algorithms", "High", 30, False),
    ("Read about REST API status codes", "REST APIs", "Medium", 5, True),
    ("Write one product teardown", "Product Management", "High", 12, False),
    ("Aptitude mock test", "Aptitude", "Low", 20, False),
    ("Practise a two-minute self introduction", "Communication Skills", "Medium", 3, True),
    ("Python comprehensions drill", "Python Programming", "Medium", 9, True),
    ("Prepare a past project story (STAR format)", "Problem Solving", "Low", 18, False),
]

RESUMES = [
    ("Python Developer v1", "Python, SQL, Flask, Git (DEMO DATA)"),
    ("Product Intern v1", "Communication, Program coordination, Excel (DEMO DATA)"),
]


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
        print("Demo data already exists. Run 'python seed.py --remove' first to recreate it.")
        return

    today = date.today()
    user = User(name=DEMO_NAME, email=DEMO_EMAIL)
    user.set_password(DEMO_PASSWORD)
    db.session.add(user)
    db.session.flush()

    resumes = []
    for name, skills in RESUMES:
        resume = Resume(user_id=user.id, name=name, skills_highlighted=skills)
        db.session.add(resume)
        resumes.append(resume)
    db.session.flush()

    applications = []
    for company, role, category, job_type, status, days_ago, resume_index in APPLICATIONS:
        application = Application(
            user_id=user.id,
            company_name=company,
            job_role=role,
            job_category=category,
            job_type=job_type,
            job_location="Remote (sample)",
            status=status,
            application_date=today - timedelta(days=days_ago) if days_ago is not None else None,
            resume_id=resumes[resume_index].id if resume_index is not None else None,
            notes=DEMO_NOTE,
        )
        db.session.add(application)
        applications.append(application)
    db.session.flush()

    for company, role, round_name, days, when, mode, status, app_index, feedback in INTERVIEWS:
        db.session.add(Interview(
            user_id=user.id,
            application_id=applications[app_index].id,
            company_name=company,
            job_role=role,
            round_name=round_name,
            interview_date=today + timedelta(days=days),
            interview_time=when,
            mode=mode,
            meeting_link="https://example.com/sample-meeting" if mode == "Online" else "Sample office, Room 1",
            status=status,
            preparation_notes=DEMO_NOTE,
            feedback=feedback,
        ))

    for title, category, priority, days, completed in PREP_TASKS:
        db.session.add(PreparationTask(
            user_id=user.id,
            title=title,
            category=category,
            priority=priority,
            target_date=today + timedelta(days=days),
            is_completed=completed,
            completed_at=datetime.now(timezone.utc) if completed else None,
        ))

    db.session.commit()
    print("Demo data created.")
    print(f"  Login:      {DEMO_EMAIL}")
    print(f"  Password:   {DEMO_PASSWORD}")
    print(f"  Records:    {len(APPLICATIONS)} applications, {len(INTERVIEWS)} interviews, "
          f"{len(PREP_TASKS)} preparation tasks, {len(RESUMES)} resume versions")
    print("  Remove with: python seed.py --remove")


if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        db.create_all()   # Safety net: no-op if the tables already exist
        if "--remove" in sys.argv:
            remove_demo_data()
        else:
            create_demo_data()
