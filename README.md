# Postgraduate CS Departmental Workshop & Speaker Portal (`workshop_portal`)

A full-stack Django web application for managing departmental technical workshops, research colloquia, seminar series, participant registrations with validated profile photos, seat reservations, and workshop proposals.

## Features Implemented

1. **Frontend & Dual-Layer Validation (`static/css/portal.css`, `static/js/portal.js`, `workshops/forms.py`)**
   - Responsive HTML5 + custom CSS layout with mobile navigation drawer.
   - Client-side JavaScript validation + server-side Django form/model validation:
     - Required fields, valid email formats, valid dates, positive seat capacities (`1–500`), logical duration (`15–480` min) and campus hours (`07:00–22:30`), non-past dates for new schedules/proposals, and duplicate `(title, session_date)` prevention.
2. **Django Templates & Dynamic Rendering (`templates/`)**
   - Reusable `base.html` with `title`, `extra_css`, `content`, and `extra_js` blocks.
   - Conditional status/capacity badges (`Upcoming`, `Today`, `Completed`, `Seats Open`, `N Left`, `Full`, `Pending Review`, `Approved`, `Declined`).
   - CSRF protection on every POST form (including POST-only logout).
3. **CRUD Operations via Django ORM (`workshops/models.py`, `workshops/views.py`)**
   - Create, Read, Update, and Delete workflows for `Workshop` records.
   - Atomic `SeatRegistration` reserve/cancel flow preventing overbooking.
   - `WorkshopProposal` submission by prospective participants and coordinator review actions.
4. **Authentication & Profile Image Management (`accounts/`)**
   - Signup, Login, Logout, and Profile view/edit pages.
   - Profile photo upload on signup and replacement/removal on profile update.
   - Strict validation on allowed extensions (`.jpg`, `.jpeg`, `.png`, `.webp`), maximum file size (`2 MB`), and Pillow image verification.
5. **Pagination (`workshops/views.py`, `templates/includes/pagination.html`)**
   - Django `Paginator` configured at **5 records per page** on both workshop catalog and proposal listings.
   - Previous, numbered pages, Next controls, filter preservation, and graceful handling of invalid/out-of-range `?page=` parameters.

## Local Quickstart

```bash
python3 manage.py migrate
python3 manage.py seed_portal
python3 manage.py runserver
```

Open `http://127.0.0.1:8000/`.

Demo accounts created by `seed_portal`:
- Coordinator: `coordinator` / `PortalCoord2026!`
- Participant: `arjun_pg` / `PortalUser2026!`

## Running Automated Tests

```bash
python3 manage.py test
```

## Git Version Control & Live Deployment

### 1. Push Incremental Commits to GitHub/GitLab
Ensure `git` is installed (on macOS: `xcode-select --install` or `brew install git`), then:

```bash
git init
git add .gitignore requirements.txt Procfile build.sh render.yaml .env.example README.md
git commit -m "chore: add deployment config and project documentation"

git add workshop_portal/ manage.py
git commit -m "feat: configure workshop_portal project settings and routing"

git add accounts/
git commit -m "feat(accounts): add signup, auth, profile model, and image validation"

git add workshops/
git commit -m "feat(workshops): add ORM CRUD, proposals, validators, pagination, and tests"

git add static/ templates/
git commit -m "feat(ui): add responsive templates, CSS theme, and client validation"

git branch -M main
git remote add origin <YOUR_GITHUB_OR_GITLAB_REPO_URL>
git push -u origin main
```

### 2. Deploy to Render (Recommended — Blueprint Ready)
1. Push the repository to GitHub/GitLab.
2. In Render Dashboard, choose **New + -> Blueprint** (uses `render.yaml`), or create a **Web Service** manually:
   - Build Command: `./build.sh`
   - Start Command: `gunicorn workshop_portal.wsgi:application --bind 0.0.0.0:$PORT`
   - Environment Variables: `SECRET_KEY`, `DEBUG=False`, `ALLOWED_HOSTS=.onrender.com`, `CSRF_TRUSTED_ORIGINS=https://*.onrender.com`, `SERVE_MEDIA=True`, `DATABASE_URL`.
3. Once deployed, verify `/` (catalog & pagination), `/accounts/signup/`, `/workshops/create/`, and `/proposals/submit/` on your live `.onrender.com` URL.
