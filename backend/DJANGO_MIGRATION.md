# Backend migration: Django + TiDB Cloud

The active backend is now `backend_django/` with the `roads` Django app.
The old FastAPI implementation is retained under `backend/app/` as a reference
during this transition; start the project with `backend/manage.py`, not
`python -m backend.app`.

## Local setup (Windows PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements-django.txt
python backend\manage.py migrate
python backend\manage.py createsuperuser
python backend\manage.py runserver 0.0.0.0:8000
```
Health: `http://127.0.0.1:8000/health`
Admin: `http://127.0.0.1:8000/admin/`

## TiDB Cloud
"Titanium database" was interpreted as **TiDB Cloud** (MySQL-compatible).
Create a TiDB Serverless/Cloud cluster and set `DATABASE_URL` to:
`mysql://USER:PASSWORD@HOST:4000/roadsense?ssl=true`
Use the CA certificate/SSL options provided by your TiDB Cloud connection
instructions if your cluster requires certificate verification. Never commit
credentials. Run `python backend/manage.py migrate` after configuring it.
For a no-cloud demo, the default SQLite database works locally.

## API endpoints
- `GET /health`
- `POST /api/v1/auth/token` with username/password
- `GET|POST /api/v1/devices`
- `GET|POST /api/v1/telemetry` (device POST accepts `X-API-Key`)
- `GET /api/v1/analytics`

This Django migration establishes the core device/telemetry path for the Pico W
demonstration. The original advanced AI, image-analysis, repair-verification,
reporting, and dashboard endpoints remain in the legacy reference backend and
are not yet ported to Django.
