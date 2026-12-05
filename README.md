&#x20;\<p align="center">   \<img src="static/img/nurseon-logo.png" alt="Nurseon logo" width="104"> \</p>

\<h1 align="center">Nurseon\</h1>

\<p align="center">   \<strong>A structured and personalized learning platform for nursing students.\</strong> \</p>

\<p align="center">   \<img src="[https://img.shields.io/badge/Django-6.1.3-0C4B33?logo=django&logoColor=white](https://img.shields.io/badge/Django-6.1.3-0C4B33?logo=django\&logoColor=white)" alt="Django 6.1.3">   \<img src="[https://img.shields.io/badge/Python-3.14.5-3776AB?logo=python&logoColor=white](https://img.shields.io/badge/Python-3.14.5-3776AB?logo=python\&logoColor=white)" alt="Python 3.14.5">   \<img src="[https://img.shields.io/badge/Database-PostgreSQL-4169E1?logo=postgresql&logoColor=white](https://img.shields.io/badge/Database-PostgreSQL-4169E1?logo=postgresql\&logoColor=white)" alt="PostgreSQL">   \<img src="[https://img.shields.io/badge/Status-Active%20Development-orange](https://img.shields.io/badge/Status-Active%20Development-orange)" alt="Active development"> \</p>

\<p align="center">   \<a href="#overview">Overview\</a> ·   \<a href="#features">Features\</a> ·   \<a href="#tech-stack">Tech Stack\</a> ·   \<a href="#getting-started">Getting Started\</a> ·   \<a href="#routes">Routes\</a> ·   \<a href="#testing">Testing\</a> ·   \<a href="#roadmap">Roadmap\</a> \</p>

---

## Overview

Nurseon is an AI nursing review website that has been developed with the intention of making the process of nursing students getting ready for nursing board exams more efficiently. This platform offers a structured and personalized learning experience through many features including AI Nurse Tutor, nursing documents, quizzes, case studies, mock nursing board exams, nursing care plans, interactive anatomy lab, surgical skills, and tracking of progress. These features make it easy for nursing students to review the necessary concepts, practice their clinical decision making, and identify their weak areas. Implementing AI with interactive learning materials will make the process of preparation easier and more convenient for nursing students.

## Features

The following ten features define the complete product scope. Account and role-based administration foundations, along with the nursing document library, are present; most other learning modules and result tracking are planned work.

### 1. AI Nurse Tutor — Planned

Let students ask nursing-related questions and receive AI-generated explanations and study guidance.

### 2. Nursing Documents — Implemented

Browse and search published nursing study materials, filter by category, read document sections and sources, and bookmark useful references.

### 3. Interactive Quizzes — Planned

Offer topic-based multiple-choice quizzes with immediate answer feedback and recorded scores.

### 4. Case Studies — Planned

Present clinical nursing scenarios for applied reasoning, with scoring and feedback after submission.

### 5. Mock Board Examination — Planned

Simulate the NLE with timed, scored examinations, selectable difficulty, and a detailed score breakdown.

### 6. Nursing Care Plans — Planned

Allow students to create, save, edit, and review structured care plans as guided learning activities.

### 7. Interactive Anatomy Lab — Planned

Support anatomy review through interactive exploration of labeled body structures.

### 8. Surgical Skills Resources — Planned

Provide step-by-step educational guides for basic nursing-related clinical procedures.

### 9. Progress Tracking and Dashboard — Partially implemented

The role-based dashboard shell exists. Recording and displaying quiz, case-study, and mock-exam results over time is planned.

### 10. User Account Management — Implemented

- Register, sign in with a username or email, manage profile information, and sign out.
- Use Django session authentication, form validation, and CSRF protection.
- Provide role-based dashboard routing and administrator tools for user accounts.

## Tech Stack

| Layer         | Technology                                               |
| ------------- | -------------------------------------------------------- |
| Backend       | Django 6.1.3                                             |
| Runtime       | Python 3.14.5 in the current development environment     |
| Frontend      | Django templates, HTML, Tailwind CSS, JavaScript         |
| Database      | PostgreSQL (Supabase), configured through `DATABASE_URL` |
| Configuration | `python-dotenv`                                          |
| Testing       | Django test framework                                    |

## Getting Started

### Prerequisites

- Python 3.14.5, or another version compatible with the pinned Django release
- PostgreSQL (Supabase) database
- Git

### 1. Clone the repository

```bash
git clone https://github.com/josephrubiojimenez/Nurseon-Jimenez-Joseph-G02.git
cd Nurseon-Jimenez-Joseph-G02
```

### 2. Create and activate a virtual environment

```bash
python -m venv venv
```

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

macOS or Linux:

```bash
source venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Copy `.env.example` to `.env` in the project root and fill in real values. Never commit `.env`. The application reads these variables:

| Variable                | Description                                                                                                                          |
| ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| `SECRET_KEY`            | Django secret key                                                                                                                    |
| `DEBUG`                 | Debug mode; defaults to `False`. Set `True` only for local development.                                                              |
| `ALLOWED_HOSTS`         | Comma-separated hostnames. Local default is `localhost,127.0.0.1`; Render's default hostname is added automatically.                 |
| `CSRF_TRUSTED_ORIGINS`  | Comma-separated full origins, including `https://`, for custom production domains. Render's default hostname is added automatically. |
| `DATABASE_URL`          | PostgreSQL connection URL. Use the Supabase Session Pooler connection URI for deployment.                                            |
| `SECURE_SSL_REDIRECT`   | HTTPS redirect; defaults to enabled in production.                                                                                   |
| `USE_X_FORWARDED_PROTO` | Set `True` on Render so Django recognizes the HTTPS protocol terminated by Render's proxy.                                           |
| `SECURE_HSTS_SECONDS`   | HSTS duration; leave at `0` until the production HTTPS domain is verified.                                                           |
| `ADMIN_EMAIL`           | Email for the configured administrator account                                                                                       |
| `ADMIN_PASSWORD`        | Password for the configured administrator account                                                                                    |
| `ADMIN_USERNAME`        | Optional administrator username; defaults to `admin`                                                                                 |

Generate a Django secret key with:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

### 5. Apply database migrations

```bash
python manage.py migrate
```

### 6. Run the development server

```bash
python manage.py runserver
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/). The root page redirects to the dashboard. Registration is available at `/accounts/signup/`.

## Administrator Setup

The project synchronizes an administrator account from `ADMIN_EMAIL`, `ADMIN_PASSWORD`, and optionally `ADMIN_USERNAME`. You can also run:

```bash
python manage.py setup_admin
```

> **Warning:** `python manage.py setup_admin` deletes every other administrator-role account. The automatic sync on server start no longer deletes anything, but it does reset the configured administrator's password to `ADMIN_PASSWORD`. Keep a database backup before running `setup_admin` on shared or production data. Use `setup_admin` rather than `createsuperuser`: roles drive the staff/superuser flags, so `createsuperuser` would create a student.

Authorized administrators manage nursing documents from the custom Admin Panel at `/dashboard/admin-panel/documents/`. Django Administration remains available for user and group administration; document models are not registered there. Authenticated users continue to browse published materials in the Nurseon document library.

On a new database, create or synchronize an administrator first, then run `python manage.py seed_documents` to add the initial nursing ethics document. The seed command is safe to rerun.

## Routes

| URL                                 | Access          | Description                                          |
| ----------------------------------- | --------------- | ---------------------------------------------------- |
| `/`                                 | Public redirect | Redirects to the dashboard                           |
| `/accounts/signup/`                 | Public          | Student registration                                 |
| `/accounts/login/`                  | Public          | Sign in                                              |
| `/accounts/logout/`                 | Authenticated   | Sign out                                             |
| `/accounts/profile/`                | Authenticated   | View and update profile                              |
| `/dashboard/`                       | Authenticated   | Student dashboard; administrators are redirected     |
| `/dashboard/admin-panel/`           | Administrator   | Manage user accounts                                 |
| `/dashboard/admin-panel/documents/` | Administrator   | Create, review, update, and delete nursing documents |
| `/documents/`                       | Authenticated   | Search and browse nursing documents                  |
| `/documents/<id>/`                  | Authenticated   | Read a document and manage its bookmark              |
| `/admin/`                           | Django staff    | Django administration for user accounts and groups   |

## Testing

Run the Django test suite with:

```bash
python manage.py test
```

No `.env` file or PostgreSQL database is needed to run the tests. When `test` is on the command line, the settings switch to an in-memory SQLite database and a throwaway secret key, and the automatic admin sync is skipped.

The suite covers registration, login and role-based redirects, profile updates, administrator user management (including demotion and password resets), the document library (search, filters, visibility rules, bookmarks), CSRF enforcement, and the custom 404 page.

To check the custom error pages manually, set `DEBUG=False` in `.env` and run `python manage.py runserver --insecure`, then open a URL that does not exist.

## Deployment Notes

- Never copy placeholder values from `.env.example` into production; configure a unique `SECRET_KEY` and `DEBUG=False` in the hosting provider.
- Keep `.env` and all credentials out of version control; `.env.example` contains placeholders only.
- Demoting an administrator revokes `is_staff` and `is_superuser`, since both flags always follow the `role` field.

### Render Deployment

Render is used to host the Django web application, while Supabase provides the PostgreSQL database.

Create a Python Web Service in Render and connect it to the GitHub repository.

Configure the service with:

| Render setting | Value                                                    |
| -------------- | -------------------------------------------------------- |
| Branch         | `main`                                                   |
| Build command  | `bash build.sh`                                          |
| Start command  | `gunicorn nurseon.wsgi:application --bind 0.0.0.0:$PORT` |

Configure the following environment variables in the Render dashboard:

| Variable                | Value                                  |
| ----------------------- | -------------------------------------- |
| `DATABASE_URL`          | Supabase Session Pooler connection URI |
| `SECRET_KEY`            | A unique generated Django secret key   |
| `DEBUG`                 | `False`                                |
| `USE_X_FORWARDED_PROTO` | `True`                                 |
| `SECURE_SSL_REDIRECT`   | `True`                                 |
| `SECURE_HSTS_SECONDS`   | `0` initially                          |
| `ADMIN_EMAIL`           | Dedicated administrator email          |
| `ADMIN_PASSWORD`        | Strong administrator password          |
| `ADMIN_USERNAME`        | Optional administrator username        |

For `DATABASE_URL`, use the **Supabase Session Pooler URI** configured for IPv4 connections. The application requires SSL for PostgreSQL connections. Keep the database password private and never commit the connection URI to GitHub.

The build script installs the requirements and runs `collectstatic`; WhiteNoise serves the collected static assets. It intentionally does not run database migrations.

After configuring the production environment variables, run the following command as a controlled one-off or pre-deploy step before serving traffic:

```bash
python manage.py migrate --noinput
```

On a new database, create or synchronize an administrator first, then run:

```bash
python manage.py seed_documents
```

The current administrator middleware synchronizes the configured `ADMIN_*` account on its first request and resets that account's password to `ADMIN_PASSWORD`. Use a dedicated strong value and do not use a shared personal password.

Keep `SECURE_HSTS_SECONDS=0` for the initial deployment. Increase it only after confirming HTTPS for the final domain; do not enable HSTS subdomains or preload unless every affected subdomain is HTTPS-ready.

Render automatically provides `RENDER_EXTERNAL_HOSTNAME`, which the Django settings use to configure `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS`. For a custom domain, add its hostname to `ALLOWED_HOSTS` and its HTTPS origin to `CSRF_TRUSTED_ORIGINS`.

The application uses Render for web hosting and Supabase for PostgreSQL database hosting. A separate Render PostgreSQL database is not required.

No `render.yaml` is required when configuring the service in the Render dashboard. The production database URL and deployment domain must be supplied through the hosting provider's configuration.

## Project Structure

```text
.
├── accounts/       # Custom user, authentication, profiles, and admin tools
├── dashboard/      # Student and administrator dashboard views
├── documents/      # Nursing document library, categories, and bookmarks
├── nurseon/        # Django settings and project URL configuration
├── static/         # Logo and JavaScript assets
├── templates/      # Shared layouts and application pages
├── build.sh        # Render dependency and static-asset build
├── manage.py       # Django management entry point
└── requirements.txt
```

## Roadmap

- [x] User registration, authentication, and profile management
- [x] Role-based dashboard shell and administrator account tools
- [ ] AI Nurse Tutor
- [x] Searchable Nursing Documents library with reading pages and bookmarks
- [ ] Interactive topic quizzes with recorded scores
- [ ] Scored clinical Case Studies
- [ ] Timed Mock Board Examination with score breakdown
- [ ] Saveable and editable Nursing Care Plans
- [ ] Interactive Anatomy Lab
- [ ] Surgical Skills Resources
- [ ] Long-term learning progress and analytics

## License

No license file is currently included in this repository.
