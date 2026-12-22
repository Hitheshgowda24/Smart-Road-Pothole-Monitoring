# RoadSense frontend

React 19 + TypeScript dashboard for the smart-road monitoring platform. This module contains authentication, overview analytics, live telemetry, damage-image upload, OpenStreetMap road conditions, history, predictive maintenance, repair verification, alerts, and server report downloads.

## Requirements

- Node.js 20.19+ or 22.12+ (the tested environment uses Node.js 24)
- A compatible backend API

## Setup

```powershell
Copy-Item .env.example .env
npm install
npm run dev
```

Open `http://localhost:5173`. The default API base is `http://localhost:8000/api/v1`.

## Environment

| Variable | Default | Purpose |
|---|---|---|
| `VITE_API_BASE_URL` | `http://localhost:8000/api/v1` | Backend API root, without a trailing slash |

Vite exposes `VITE_*` values to the browser. Never place secrets in these variables.

## Backend contract

The client uses JWT bearer authentication and the FastAPI resources implemented in this workspace:

- `POST /auth/token` and `GET /auth/me`
- `GET /devices`, `/segments`, `/telemetry`, `/detections`, `/repairs`, and `/alerts`
- `POST /detections/upload` with multipart field `image` and optional `segment_id`
- `GET /analytics/summary`
- `GET /maintenance/predictions`; `GET`/`POST /maintenance/requests`; `PATCH /maintenance/requests/{id}`
- `POST /repairs` with a maintenance request ID and before/after uploaded image IDs
- `POST /alerts/{id}/acknowledge`; alert filtering uses `status_filter`
- `GET /reports/telemetry.csv` and `GET /reports/summary.pdf`

Telemetry and detection history use timezone-aware `start` and `end` query parameters. The report endpoints generate current server exports on demand and do not provide an archive or date-filtered report generation. `src/api/client.ts`, `src/api/types.ts`, and `src/api/adapters.ts` isolate endpoint calls, backend field normalization, and asset URLs.

Adapters preserve explicit simulation labels. The UI never generates statistics, detections, repair scores, map points, or live telemetry. Empty API results stay empty.

## Authentication

The access token is stored in `localStorage` under `roadsense_access_token` and sent as `Authorization: Bearer <token>`. A `401` clears the token and returns the user to login. For higher-assurance deployment, prefer same-site secure HTTP-only cookies if the backend supports them.

## Commands

```powershell
npm run dev        # development server
npm run typecheck  # strict TypeScript validation
npm run build      # TypeScript + production Vite build
npm run preview    # preview the production build
```

## Map and downloads

Map tiles use OpenStreetMap and require network access. The production deployment must follow the OpenStreetMap tile usage policy or use an approved tile provider. Report downloads retain bearer authorization for API URLs and use server `Content-Disposition` filenames when provided.
