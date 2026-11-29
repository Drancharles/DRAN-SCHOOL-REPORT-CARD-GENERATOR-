# DRAN — School Report Card Generator

A Flask web app for generating school report cards, with per-school admin
accounts, optional school badge and student photos, and an audit log.

## What's included

- `app.py` — application factory, seeds the admin account on first run
- `config.py` — settings (reads env vars so you never hardcode secrets)
- `extensions.py` — shared Flask-SQLAlchemy / Flask-Login instances
- `models.py` — User, RegistrationCode, Student, Subject, Score, AuditLog
- `auth.py` — login, registration (code-gated), logout
- `main.py` — dashboard, subjects, students, scores, school settings, report card
- `admin.py` — admin-only: generate registration codes, view users, view audit log
- `templates/` — all pages (login, register, dashboard, subjects, students,
  student scores, school settings, report card, admin dashboard)
- `static/css/style.css` — shared stylesheet
- `requirements.txt`, `render.yaml` — deployment
- `seed.py` — optional manual DB init

## How it works

- **Admin account** is seeded automatically the first time the app runs:
  - Username: `busagwa`
  - Password: `112233`
  - **Change this password after your first login** by registering a new
    admin manually in the database, or by adding a "change password" route
    (not included by default — ask if you want this added).
- **Registration codes**: the admin generates a code from `/admin` (format
  `BUS-XXXXXX`). A new teacher/school signs up at `/register` with that code,
  a username, a password, and their school name. Each code can only be used
  once.
- **Per-account data**: each registered user manages their own subjects,
  students, and report cards — one account's data isn't visible to another
  (except the admin, who sees the user list and audit log, not individual
  student data).
- **School badge & student photos**: both optional, uploaded as images
  (png/jpg/jpeg/gif/webp, 5 MB max) and shown on the report card if present.
- **Audit log**: every registration, login, logout, student/subject add or
  delete, registration-code generation, and report-card generation is logged
  with username, action, detail, and timestamp — visible to the admin at
  `/admin`.

## Running locally

```bash
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Visit `http://localhost:5000`, sign in as `busagwa` / `112233`.

## Deploying to Render

1. Push this project to a GitHub repo.
2. In Render, choose **New → Blueprint** and point it at the repo — Render
   will read `render.yaml` automatically. Or choose **New → Web Service**
   manually with:
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn app:app`
3. Set environment variables in the Render dashboard (or let `render.yaml`
   do it): `SECRET_KEY`, `ADMIN_USERNAME`, `ADMIN_PASSWORD`.

### Important: data persistence

Render's **free web service plan has an ephemeral filesystem** — anything
written to disk (including the SQLite database and uploaded images) is
**wiped on every redeploy or restart**. For a real deployment you have two
options:

1. **Add a Render persistent disk** (paid) and point `SQLALCHEMY_DATABASE_URI`
   and the upload folders at a path on that disk, or
2. **Use a managed database** — add a free Render Postgres instance, uncomment
   the `databases:` block in `render.yaml` and the `DATABASE_URL` env var, and
   your data will survive redeploys. (Uploaded images would still need a
   persistent disk or external storage like S3/Cloudinary if you don't want
   them lost on redeploy — ask if you'd like that wired in.)

## Changing the admin password

The simplest way right now is to set `ADMIN_PASSWORD` as an environment
variable on Render *before* the first deploy (it's only used to seed the
account once). If the admin account already exists, changing the env var
won't update it — you'd need to update the database directly, or ask for a
"change password" page to be added.
