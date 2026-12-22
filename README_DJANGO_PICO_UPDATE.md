# RoadSense — Wokwi live dashboard edition

## What is included
- Django REST API with SQLite demo storage and optional TiDB Cloud/MySQL configuration.
- Raspberry Pi Pico W MicroPython simulation for Wokwi.
- A simplified React dashboard with four main sections: Live Dashboard, 3D Road Model, Reading History and Alerts.
- A virtual road scene driven by the same telemetry received from Wokwi (no fake browser-side sensor values).
- AUTO mode cycles a repeatable sensor pattern; MANUAL mode uses the Wokwi potentiometer. The blue button switches modes.

## Start the application (Windows)
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-core.txt
cd frontend
npm install
cd ..
.\start-app.ps1
```
The dashboard opens at `http://localhost:5173`. The classroom dashboard does not require login.

## Connect Wokwi to Django
Wokwi is remote, so it cannot post to `localhost`. Start Django on port 8000, expose that port using a temporary public HTTPS tunnel (for example `cloudflared tunnel --url http://localhost:8000`), and set the current tunnel address in `wokwi/main.py`:

`API_URL = "https://YOUR-CURRENT-TUNNEL/api/v1/telemetry"`

Keep the tunnel running. Start the Wokwi simulation and check its Serial Monitor. A successful POST prints `Sent: 201`. The Live Dashboard and 3D Road Model poll Django every two seconds.

See `wokwi/README.md` for detailed steps and troubleshooting.

## Database
The default is local SQLite for a quick virtual demonstration. To use TiDB Cloud, set `DATABASE_URL` in the environment to the MySQL-compatible TiDB connection string (including TLS/SSL as required by your TiDB cluster) before starting Django.

## Important distinction
The 3D model is a browser visualization of the actual Wokwi telemetry; it is not a separate physical device or a second simulator. A live connection requires the user to configure and keep an active public tunnel URL in `wokwi/main.py`.
