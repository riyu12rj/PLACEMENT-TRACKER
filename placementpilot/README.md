# PlacementPilot - Smart Placement Tracker

PlacementPilot is a full-stack web app that helps students track internship and job applications, interviews, offers, and preparation progress in one place. It is built with Python and Flask, uses SQLite for local development, and can move to PostgreSQL without code changes.

Built as a portfolio project. It demonstrates backend development, database design, authentication, a REST API, data visualisation, and secure file handling.

---

## Features

- **Dashboard:** summary cards, applications per month, status breakdown, applications by category, and interview-to-offer conversion, all calculated from your data.
- **Application tracker:** add, view, edit, and delete applications, with search, filters by status and category, and sorting by date.
- **Kanban pipeline:** drag applications between Interested, Applied, Assessment, Interview, Offer, and Rejected. A "Move to" menu works on touch screens.
- **Interviews:** upcoming, needs-update, completed, and cancelled lists, with a live countdown to each upcoming interview.
- **Preparation tracker:** tasks grouped by category, with priorities, target dates, and progress bars.
- **Resume versions:** named versions with highlighted skills, optional PDF or DOCX upload, and owner-only download.
- **Analytics:** success rate, interview conversion, monthly trend, category mix, and company breakdown, with each formula explained on the page.
- **REST API:** JSON endpoints for applications, interviews, preparation tasks, and stats, with token authentication.
- **Security:** hashed passwords, CSRF protection, per-user data isolation, security headers, a Content Security Policy, and validated file uploads.
- **Responsive design:** works on desktop, tablet, and mobile.

---

## Tech stack

| Area | Technology |
|---|---|
| Language | Python 3.11+ |
| Web framework | Flask 3 |
| Database and ORM | SQLAlchemy 2 via Flask-SQLAlchemy; SQLite locally, PostgreSQL in production |
| Migrations | Flask-Migrate (Alembic) |
| Authentication | Flask-Login; Werkzeug password hashing |
| Forms and CSRF | Flask-WTF, WTForms |
| Frontend | HTML5, CSS3, Bootstrap 5, vanilla JavaScript |
| Charts | Chart.js 4 |
| Testing | pytest |

---

## Architecture

The app uses the **application factory** pattern and **blueprints**:

```
placementpilot/
├── config.py              Settings, read from environment variables (.env)
├── run.py                 Starts the development server
├── seed.py                Creates or removes clearly marked demo data
├── requirements.txt       Pinned dependencies
├── pytest.ini             Test configuration
├── .env.example           Template for your secret settings
├── .gitignore
├── app/
│   ├── __init__.py        create_app(): wires extensions, blueprints, error pages, security headers
│   ├── extensions.py      db, login_manager, migrate, csrf (created once, attached in create_app)
│   ├── models.py          Database tables (SQLAlchemy classes) and shared choice lists
│   ├── forms.py           Validated forms (Flask-WTF)
│   ├── stats.py           All dashboard and analytics calculations
│   ├── files.py           Secure resume upload storage
│   ├── utils.py           get_owned_or_404(): ownership check used by every route
│   ├── api.py             REST API (/api/v1): tokens, validation, serialisers, endpoints
│   ├── routes/            One file per feature area (blueprint)
│   │   ├── main.py        Home and dashboard
│   │   ├── auth.py        Register, login, logout
│   │   ├── applications.py
│   │   ├── pipeline.py    Kanban board and status endpoint
│   │   ├── interviews.py
│   │   ├── prep.py        Preparation tracker
│   │   ├── resumes.py     Resume versions and downloads
│   │   ├── analytics.py
│   │   └── account.py     API token management
│   ├── templates/         Jinja2 pages (base layout, feature folders, shared macros)
│   └── static/
│       ├── css/style.css
│       └── js/            charts.js, pipeline.js, countdown.js, confirm.js
└── tests/                 pytest suite
```

**Request flow:** a browser request reaches a blueprint route, which checks login and ownership, validates the form, reads or writes the database through the models, and renders a template. API requests follow the same path but authenticate with a token and return JSON.

**Ownership rule:** every personal record has a `user_id`. Every route loads records with `get_owned_or_404()`, which returns 404 for both missing records and records belonging to someone else.

---

## Database schema

| Table | Key columns | Relationships |
|---|---|---|
| `users` | id, name, email (unique), password_hash, created_at | Owns all records below |
| `resumes` | id, user_id, name, skills_highlighted, file_name | Many applications may use one resume |
| `applications` | id, user_id, resume_id, company_name, job_role, job_category, job_type, job_location, job_url, job_description, application_date, deadline, status, notes | Has many interviews; resume_id is cleared if the resume is deleted |
| `interviews` | id, user_id, application_id, company_name, job_role, round_name, interview_date, interview_time, mode, meeting_link, status, preparation_notes, feedback | application_id is cleared if the application is deleted |
| `preparation_tasks` | id, user_id, title, category, priority, target_date, is_completed, completed_at | - |
| `api_tokens` | id, user_id, name, token_hash (unique), created_at, last_used_at | Only a SHA-256 hash of each token is stored |

Deleting a user deletes all of their records.

---

## Installation (Windows, VS Code)

**Requirements:** Python 3.11 or newer. Check with `python --version`.

1. Open the `placementpilot` folder in VS Code and open a terminal.
2. Create and activate a virtual environment:
   ```bat
   python -m venv venv
   venv\Scripts\activate
   ```
3. Install the dependencies:
   ```bat
   pip install -r requirements.txt
   ```
4. Create your settings file:
   ```bat
   copy .env.example .env
   ```
   Open `.env` and replace `SECRET_KEY` with a long random value. Generate one with:
   ```bat
   python -c "import secrets; print(secrets.token_hex(32))"
   ```
5. Create the database tables. Run these commands only the first time (`flask db init` is skipped if the `migrations` folder already contains files):
   ```bat
   set FLASK_APP=run.py
   flask db init
   flask db migrate -m "initial tables"
   flask db upgrade
   ```
   In PowerShell, use `$env:FLASK_APP="run.py"` instead of `set`.
   When you update the project later, run only `flask db migrate -m "describe change"` and `flask db upgrade`.

6. Start the app:
   ```bat
   python run.py
   ```
   Open http://127.0.0.1:5000 in your browser.

---

## Demo data

To explore the app with realistic sample records:

```bat
python seed.py
```

This creates a demo account:

- **Email:** demo@placementpilot.test
- **Password:** demo-password-123

It also creates 10 applications, 5 interviews, 10 preparation tasks, and 2 resume versions. All companies are fictional, and the records are marked "DEMO DATA". To remove them:

```bat
python seed.py --remove
```

---

## Running the tests

```bat
pytest
```

The suite contains 52 tests across these areas:

- **Authentication:** password hashing, duplicate emails, login failures, protected pages, logout method, and open-redirect protection.
- **Models:** password checks and cascading deletes.
- **Applications:** creating, viewing, editing, deleting, validation rules, and ownership.
- **Statistics:** the documented formulas, empty accounts, per-user isolation, and upcoming interviews.
- **API:** token authentication, validation, status codes, pagination, ownership, partial updates, stats, and token revocation.
- **File uploads:** allowed types, renamed executables, empty files, and path-traversal attempts.
- **Pages:** every logged-in page loads, security headers are set, and no inline event handlers remain.

Tests use a temporary database, so your real data is never touched.

---

## REST API

**Base URL:** `http://127.0.0.1:5000/api/v1`

### Authentication

Create a token on the **API tokens** page in the app. The token is shown once, so copy it then. Send it with every request:

```
Authorization: Bearer pp_your_token_here
```

Tokens are stored as hashes. Revoke a token from the same page at any time.

### Endpoints

| Method | Path | Purpose | Success code |
|---|---|---|---|
| GET | `/applications` | List your applications (paginated) | 200 |
| POST | `/applications` | Create an application | 201 |
| GET | `/applications/{id}` | Get one application | 200 |
| PATCH | `/applications/{id}` | Update some fields | 200 |
| DELETE | `/applications/{id}` | Delete an application | 204 |
| GET | `/interviews` | List interviews (paginated) | 200 |
| POST | `/interviews` | Create an interview | 201 |
| GET | `/interviews/{id}` | Get one interview | 200 |
| PATCH | `/interviews/{id}` | Update some fields | 200 |
| DELETE | `/interviews/{id}` | Delete an interview | 204 |
| GET | `/prep-tasks` | List preparation tasks (paginated) | 200 |
| POST | `/prep-tasks` | Create a task | 201 |
| GET | `/prep-tasks/{id}` | Get one task | 200 |
| PATCH | `/prep-tasks/{id}` | Update some fields (including `is_completed`) | 200 |
| DELETE | `/prep-tasks/{id}` | Delete a task | 204 |
| GET | `/stats` | Dashboard numbers as JSON | 200 |

### Query parameters

- `page` and `per_page` (max 100) on all list endpoints.
- `/applications`: `status`, `category`, `q` (searches company and role).
- `/interviews`: `status`, `upcoming=1`.
- `/prep-tasks`: `category`, `completed=true` or `false`.

### Example

```bash
curl -X POST http://127.0.0.1:5000/api/v1/applications \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"company_name": "Acme", "job_role": "Python Intern", "job_category": "Software Development", "job_type": "Internship", "status": "Applied"}'
```

### Errors

Every error uses the same shape:

```json
{
  "error": {
    "code": "validation_error",
    "message": "Some fields are invalid.",
    "details": { "status": "Must be one of: Interested, Applied, ..." }
  }
}
```

| Status | Meaning |
|---|---|
| 400 | Malformed JSON or a bad query parameter |
| 401 | Missing, invalid, or revoked token |
| 404 | Record not found, or it belongs to another user |
| 422 | JSON is valid but a field is invalid |

---

## Security

- Passwords are hashed with Werkzeug's default scrypt-based method. Plain passwords are never stored.
- CSRF tokens protect every web form. Logout requires a POST request.
- Every query is filtered by the logged-in user, and ownership is checked on every route.
- Redirects after login are restricted to pages on this site.
- Resume uploads are checked by extension and by file contents. Files get random names, live in per-user folders, and are downloadable only by their owner.
- API tokens are stored as SHA-256 hashes. The API uses tokens, not cookies, so it is exempt from CSRF checks.
- Browser security headers are sent with every response, including a Content Security Policy that blocks inline scripts.
- Session and remember-me cookies are HTTP-only and SameSite=Lax. Set `SESSION_COOKIE_SECURE=true` when the site uses HTTPS.
- Error pages never show stack traces, and debug mode is for local development only.

---

## Deployment notes

For a production or public deployment:

1. Set a strong `SECRET_KEY` and keep `.env` out of version control.
2. Set `SESSION_COOKIE_SECURE=true` and serve the site over HTTPS.
3. Point `DATABASE_URL` at PostgreSQL, for example `postgresql://user:password@host:5432/placementpilot`. Install `psycopg2-binary` if you switch.
4. Turn off debug mode. Change `app.run(debug=True)` in `run.py` to `app.run()`, or run with a production server such as gunicorn on Linux.
5. Run `flask db upgrade` on the server before starting the app.

---

## Screenshots

*Add screenshots after running the demo data:*

- `docs/screenshots/dashboard.png`: dashboard with charts
- `docs/screenshots/pipeline.png`: Kanban board
- `docs/screenshots/analytics.png`: analytics page
- `docs/screenshots/api-tokens.png`: API token page

---

## Known limitations

- Login attempts are not rate-limited yet. A production deployment should add rate limiting, for example with Flask-Limiter.
- There is no password reset by email.
- Each application stores its current status only, not a full history. Conversion metrics are therefore approximations, as the analytics page explains.
- Charts load Chart.js from a CDN, so they need an internet connection.
- Resume files are checked by their first bytes, not scanned for malware. Only upload files from sources you trust.
- The app is designed for a single user per account. Team sharing is not included.

---

## Future improvements

- Rate limiting and account lockout after repeated failed logins.
- Password reset by email.
- Status history, so conversion metrics can be exact.
- Email or calendar reminders for upcoming interviews.
- Import and export of applications as CSV.
- Dark mode.
- Automated deployment with Docker.

---

## Licence

Shared as a learning and portfolio project. Add a licence file before publishing if you want others to reuse the code.
