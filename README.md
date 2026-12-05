# Nurseon

<p align="center">
  <img src="static/img/nurseon-logo.png" alt="Nurseon logo" width="104">
</p>

<h1 align="center">Nurseon</h1>

<p align="center">
  <strong>A structured and personalized learning platform for nursing students.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Django-6.1.3-0C4B33?logo=django&logoColor=white" alt="Django 6.1.3">
  <img src="https://img.shields.io/badge/Python-3.14.5-3776AB?logo=python&logoColor=white" alt="Python 3.14.5">
  <img src="https://img.shields.io/badge/Database-PostgreSQL-4169E1?logo=postgresql&logoColor=white" alt="PostgreSQL">
  <img src="https://img.shields.io/badge/Status-Deployed-brightgreen" alt="Deployed">
</p>

<p align="center">
  <a href="#overview">Overview</a> ·
  <a href="#features">Features</a> ·
  <a href="#tech-stack">Tech Stack</a> ·
  <a href="#getting-started">Getting Started</a> ·
  <a href="#routes">Routes</a> ·
  <a href="#testing">Testing</a> ·
  <a href="#deployment">Deployment</a> ·
  <a href="#roadmap">Roadmap</a>
</p>

---

## Project Links

- **Live Deployment:** https://nurseon-jimenez-joseph-g02.onrender.com
- **GitHub Repository:** https://github.com/sepjimenez/Nurseon-Jimenez-Joseph-G02
- **Final SRS:** `docs/Nurseon-Jimenez-Joseph-SRS.pdf`

## Overview

Nurseon is an AI nursing review website designed to help nursing students prepare for their nursing board examinations. It aims to provide a structured and personalized learning experience through features such as an AI Nurse Tutor, nursing documents, quizzes, case studies, mock nursing board examinations, nursing care plans, an interactive anatomy lab, surgical skills resources, and progress tracking.

These features are intended to help nursing students review important concepts, practice clinical decision-making, and identify areas that need improvement.

The current implementation includes user account management, role-based access, a nursing document library, and administrator tools. Other learning modules are planned for future development.

## Features

The following features define the product scope. Their implementation status is indicated below.

### 1. AI Nurse Tutor — Planned

Allow students to ask nursing-related questions and receive AI-generated explanations and study guidance.

### 2. Nursing Documents — Implemented

- Browse and search published nursing study materials.
- Filter documents by category.
- Read document content and sources.
- Bookmark and remove bookmarks from useful references.

### 3. Interactive Quizzes — Planned

Provide topic-based multiple-choice quizzes with immediate answer feedback and recorded scores.

### 4. Case Studies — Planned

Present clinical nursing scenarios for applied reasoning, with scoring and feedback after submission.

### 5. Mock Board Examination — Planned

Simulate the Nursing Licensure Examination through timed and scored examinations with selectable difficulty.

### 6. Nursing Care Plans — Planned

Allow students to create, save, edit, and review structured nursing care plans.

### 7. Interactive Anatomy Lab — Planned

Support anatomy review through interactive exploration of labeled body structures.

### 8. Surgical Skills Resources — Planned

Provide educational guides covering basic nursing-related clinical procedures.

### 9. Progress Tracking and Dashboard — Partially Implemented

The role-based dashboard is implemented. Tracking quiz, case-study, and mock-examination results over time is planned. Some dashboard progress indicators are currently placeholders and should not be interpreted as actual recorded learning results.

### 10. User Account Management — Implemented

- Register and sign in using a username or email.
- View and update profile information.
- Sign out securely.
- Use Django session authentication and CSRF protection.
- Access role-based dashboards and administrator tools.

### 11. Administrator Management — Implemented

- Manage user accounts and roles through the administrator interface.
- Manage nursing documents through the custom Admin Panel.
- Use Django Administration for user and group administration.

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Django 6.1.3 |
| Runtime | Python 3.14.5 |
| Frontend | Django Templates, HTML, Tailwind CSS, JavaScript |
| Database | PostgreSQL (Supabase) |
| Database Configuration | dj-database-url |
| Environment Configuration | python-dotenv |
| Static File Serving | WhiteNoise |
| Production Server | Gunicorn |
| Testing | Django Test Framework |
| Hosting | Render |

## Getting Started

### Prerequisites

- Python 3.14.5 or a compatible Python version
- PostgreSQL database (Supabase)
- Git

### 1. Clone the repository

```bash
git clone https://github.com/sepjimenez/Nurseon-Jimenez-Joseph-G02.git
cd Nurseon-Jimenez-Joseph-G02
```

### 2. Create and activate a virtual environment

```bash
python -m venv venv
```

**Windows PowerShell:**

```powershell
.\venv\Scripts\Activate.ps1
```

**Windows Command Prompt:**

```cmd
venv\Scripts\activate
```

**macOS or Linux:**

```bash
source venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Copy `.env.example` to `.env` in the project root and replace the placeholder values.

Never commit your `.env` file or expose your database credentials.

| Variable | Description |
|---|---|
| `SECRET_KEY` | Django secret key |
| `DEBUG` | Debug mode. Use `True` locally and `False` in production. |
| `ALLOWED_HOSTS` | Comma-separated allowed hostnames |
| `CSRF_TRUSTED_ORIGINS` | Comma-separated trusted origins, including `https://` |
| `DATABASE_URL` | PostgreSQL connection URL from Supabase |
| `SECURE_SSL_REDIRECT` | Enables HTTPS redirection in production |
| `USE_X_FORWARDED_PROTO` | Allows Django to recognize HTTPS behind Render's proxy |
| `SECURE_HSTS_SECONDS` | HSTS duration; keep at `0` until HTTPS is verified |
| `ADMIN_EMAIL` | Email for the configured administrator account |
| `ADMIN_PASSWORD` | Password for the configured administrator account |
| `ADMIN_USERNAME` | Optional administrator username; defaults to `admin` |

Generate a Django secret key using:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

For local development, configure your Supabase PostgreSQL connection URI in `DATABASE_URL`. Use the Session Pooler URI when connecting through an IPv4 network.

### 5. Apply database migrations

```bash
python manage.py migrate
```

### 6. Run the development server

```bash
python manage.py runserver
```

Open:

```text
http://127.0.0.1:8000/
```

The root page redirects to the dashboard. Student registration is available at `/accounts/signup/`.

## Administrator Setup

The project supports administrator synchronization using the following environment variables:

- `ADMIN_EMAIL`
- `ADMIN_PASSWORD`
- `ADMIN_USERNAME` (optional)

You can also run the administrator setup command:

```bash
python manage.py setup_admin
```

> **Warning:** `python manage.py setup_admin` deletes every other administrator-role account. The automatic synchronization on server start does not delete other administrators, but it resets the configured administrator's password to `ADMIN_PASSWORD`. Keep a database backup before running this command on shared or production data.

Use `setup_admin` instead of `createsuperuser`. The project's role system controls the staff and superuser flags.

Authorized administrators manage nursing documents through the custom Admin Panel at:

```text
/dashboard/admin-panel/documents/
```

Django Administration remains available for user and group administration. Document models are managed through the custom Admin Panel.

On a new database, create or synchronize an administrator first, then run:

```bash
python manage.py seed_documents
```

This adds the initial nursing ethics document. The seed command is safe to run again.

## Routes

| URL | Access | Description |
|---|---|---|
| `/` | Public redirect | Redirects to the dashboard |
| `/accounts/signup/` | Public | Student registration |
| `/accounts/login/` | Public | Sign in |
| `/accounts/logout/` | Authenticated | Sign out |
| `/accounts/profile/` | Authenticated | View and update profile |
| `/dashboard/` | Authenticated | Student dashboard; administrators are redirected |
| `/dashboard/admin-panel/` | Administrator | Manage user accounts |
| `/dashboard/admin-panel/documents/` | Administrator | Manage nursing documents |
| `/documents/` | Authenticated | Search and browse nursing documents |
| `/documents/<id>/` | Authenticated | Read a document and manage its bookmark |
| `/admin/` | Django staff | Django administration for users and groups |

## Testing

Run the Django test suite using:

```bash
python manage.py test
```

The test configuration uses an in-memory SQLite database and a test-only secret key. A production PostgreSQL connection and local `.env` file are not required to run the test suite.

The test suite covers:

- User registration and authentication
- Login and role-based redirects
- Profile updates
- Administrator user management
- Administrator demotion and password resets
- Nursing document search and filtering
- Document visibility rules
- Bookmark functionality
- CSRF enforcement
- Custom 404 page

## Deployment

Nurseon is deployed using **Render** for the Django web application and **Supabase** for the PostgreSQL database.

**Live application:** https://nurseon-jimenez-joseph-g02.onrender.com

### Render Configuration

The Render web service is connected to the GitHub repository and deploys from the `main` branch.

| Render Setting | Value |
|---|---|
| Branch | `main` |
| Build Command | `bash build.sh` |
| Start Command | `gunicorn nurseon.wsgi:application --bind 0.0.0.0:$PORT` |

### Environment Variables

Configure these environment variables in the Render dashboard:

| Variable | Value |
|---|---|
| `DATABASE_URL` | Supabase Session Pooler connection URI |
| `SECRET_KEY` | A unique generated Django secret key |
| `DEBUG` | `False` |
| `USE_X_FORWARDED_PROTO` | `True` |
| `SECURE_SSL_REDIRECT` | `True` |
| `SECURE_HSTS_SECONDS` | `0` initially |
| `ADMIN_EMAIL` | Dedicated administrator email |
| `ADMIN_PASSWORD` | Strong administrator password |
| `ADMIN_USERNAME` | Optional administrator username |

For `DATABASE_URL`, use the **Supabase Session Pooler URI** configured for IPv4 connections. The application requires SSL for PostgreSQL connections.

Keep your database password and connection URI private. Never commit them to GitHub.

### Build and Static Files

The `build.sh` script installs the project dependencies and collects static files:

```bash
python -m pip install -r requirements.txt
python manage.py collectstatic --no-input
```

WhiteNoise serves the collected static assets in production.

### Database Migrations

The build script intentionally does not run database migrations.

After configuring the production environment variables, run the following command as a controlled one-off or pre-deployment step:

```bash
python manage.py migrate --noinput
```

### Initial Database Setup

On a new production database, create or synchronize an administrator first. Then run:

```bash
python manage.py seed_documents
```

The administrator middleware synchronizes the configured `ADMIN_*` account on its first request and resets that account's password to `ADMIN_PASSWORD`. Use a dedicated strong password.

### Production Security

- Keep `DEBUG=False` in production.
- Use a unique production `SECRET_KEY`.
- Keep database credentials outside the repository.
- Use HTTPS and secure cookies.
- Keep `SECURE_HSTS_SECONDS=0` during initial deployment.
- Increase HSTS only after confirming that the production HTTPS domain works correctly.
- Do not enable HSTS subdomains or preload unless every affected subdomain supports HTTPS.

Render automatically provides `RENDER_EXTERNAL_HOSTNAME`. The Django settings use this value to configure `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS`.

For a custom domain, add its hostname to `ALLOWED_HOSTS` and its HTTPS origin to `CSRF_TRUSTED_ORIGINS`.

A separate Render PostgreSQL database is not required because Supabase provides the PostgreSQL database.

### Render Free Instance Note

The application is hosted on Render's free instance. After a period of inactivity, the service may spin down. The first request after inactivity can take longer while the instance starts again. This is expected behavior for the free hosting tier.

## Test Accounts

The following dedicated accounts are available for testing the deployed application.

| Role | Username / Email | Password |
|---|---|---|
| Administrator | `adminnurseon@gmail.com` | Add the current dedicated test password |
| Student | `jayrubiojimenez@gmail.com` | Add the current dedicated test password |

Use only dedicated test-account credentials in this section. Do not publish personal passwords, production administrator credentials, database credentials, or secret keys.

### Suggested Test Scenarios

**Student account:**
- Sign in to the application.
- Access the student dashboard.
- Browse and search nursing documents.
- Filter documents by category.
- Open and read a nursing document.
- Bookmark and remove bookmarks.

**Administrator account:**
- Sign in to the application.
- Access the administrator dashboard.
- Manage user accounts and roles.
- Open the custom Admin Panel.
- Create, update, and manage nursing documents.

## Project Structure

```text
.
├── accounts/       # Custom user, authentication, profiles, and admin tools
├── dashboard/      # Student and administrator dashboard views
├── documents/      # Nursing document library, categories, and bookmarks
├── nurseon/        # Django settings and project URL configuration
├── static/         # Logo and JavaScript assets
├── staticfiles/    # Collected static assets
├── templates/      # Shared layouts and application pages
├── docs/           # Project documentation
├── build.sh        # Render dependency and static-asset build
├── manage.py       # Django management entry point
└── requirements.txt
```

## Roadmap

- [x] User registration, authentication, and profile management
- [x] Role-based dashboard shell
- [x] Administrator account management
- [x] Searchable nursing documents library
- [x] Document reading pages and bookmarks
- [ ] AI Nurse Tutor
- [ ] Interactive topic quizzes with recorded scores
- [ ] Scored clinical case studies
- [ ] Timed mock board examination with score breakdown
- [ ] Saveable and editable nursing care plans
- [ ] Interactive anatomy lab
- [ ] Surgical skills resources
- [ ] Long-term learning progress and analytics

## License

No license file is currently included in this repository.