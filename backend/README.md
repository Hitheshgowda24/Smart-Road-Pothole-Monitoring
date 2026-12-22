# Smart-road backend

FastAPI, SQLAlchemy 2, and Pydantic backend for authenticated people and devices. SQLite is the default; any SQLAlchemy PostgreSQL URL can be supplied through `DATABASE_URL`.

## Setup (PowerShell)

Run from the workspace root with Python 3.11–3.15. Python 3.12 is recommended when installing the optional AI stack.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
# Optional vision and ML runtime:
python -m pip install -r ai_service\requirements-ai.txt
Copy-Item backend\.env.example backend\.env
$env:JWT_SECRET = "replace-with-at-least-32-random-characters"
$env:API_KEY_PEPPER = "replace-with-an-independent-random-secret"
python -m backend.app
```

OpenAPI is at `http://127.0.0.1:8000/docs`; health is at `/health`. The schema is created on startup. Uploaded files are generated under `UPLOAD_DIR` and served from `/media`.

The app reads environment variables directly. PowerShell does not automatically load `backend/.env`; set them in the shell or use your preferred environment loader. `CORS_ORIGINS` is a comma-separated allowlist and defaults to the local Vite development and preview origins, `http://localhost:5173,http://localhost:4173`. Report responses expose `Content-Disposition` so browser downloads can retain server filenames.

## Explicit development seed

Set `$env:SEED_DEVELOPMENT_DATA = "true"` before startup to create these development-only users:

- Administrator: `admin` / `admin123!`
- Maintenance: `maintenance` / `maint123!`

Seeding is opt-in, disabled by default, idempotent, and rejected when `ENVIRONMENT=production`. It creates the two users plus three road segments, NODE_001/NODE_002/NODE_003, labelled simulated telemetry, alerts, and rule-baseline predictions so the integrated dashboard has an honest demonstration dataset. Development-only node keys are documented in the root `README.md`. Change or remove all seeded credentials outside local demonstrations.

## Authentication

Request a short-lived bearer token:

```powershell
$token = (Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/auth/token -ContentType "application/x-www-form-urlencoded" -Body "username=admin&password=admin123%21").access_token
$headers = @{ Authorization = "Bearer $token" }
```

Administrators create a device through `POST /api/v1/devices`. The response returns its API key exactly once. The database stores only an HMAC hash. Devices send the complete credential in `X-API-Key` to `/api/v1/telemetry` and `/api/v1/devices/heartbeat`.

## API groups

- `/api/v1/auth/token`, `/api/v1/auth/me`, `/api/v1/auth/users`
- `/api/v1/devices`, `/api/v1/segments`
- `/api/v1/telemetry`
- `/api/v1/detections` and `/api/v1/detections/upload`
- `/api/v1/maintenance`
- `/api/v1/repairs`
- `/api/v1/alerts`
- `/api/v1/analytics`
- `/api/v1/reports/telemetry.csv`, `/api/v1/reports/summary.pdf`

Telemetry timestamps must be timezone-aware and inside the configured acceptance window. A device-scoped idempotency key makes retries safe. High anomaly readings create alerts. Device list retrieval marks stale online devices offline.

Uploads accept JPEG, PNG, or WebP with matching signatures and enforce `MAX_UPLOAD_BYTES`. User filenames are never used for storage. If RDD weights or Ultralytics are absent, upload results explicitly say `model_unavailable` and persist no detections. Set `RDD_WEIGHTS_PATH` only to compatible weights labelled with D00/D10/D20/D40.

Maintenance prediction always has a documented rule baseline. Set `MAINTENANCE_MODEL_PATH` to a versioned artifact created by the AI training command to use RandomForest; every response labels `method` and `model_version`.

## Tests

```powershell
python -m pytest backend\tests ai_service\tests -q
python -m compileall -q backend ai_service
```

PostgreSQL is configured by a URL such as `postgresql+psycopg://user:password@localhost/smartroad`. PostgreSQL execution requires a reachable server and was not substituted with an unverified claim.

## Simulator

After creating a device, send labelled simulated observations through the real API:

```powershell
python -m backend.scripts.simulate --api-key "node_uid.returned-secret" --count 20
```
