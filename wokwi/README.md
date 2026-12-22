# Wokwi Raspberry Pi Pico W — live dashboard connection

## Start the Django API
1. In the project root, create/activate a Python virtual environment.
2. Install dependencies: `pip install -r requirements-core.txt`.
3. Run migrations: `python manage.py migrate` (from the folder containing `manage.py`; see the root start guide).
4. Start Django listening on all interfaces: `python backend/manage.py runserver 0.0.0.0:8000` is the legacy command; for this Django project use `python manage.py runserver 0.0.0.0:8000` from the project root if manage.py is there, otherwise `python backend/manage.py runserver 0.0.0.0:8000`.

## Expose the API to Wokwi
Wokwi is a remote simulator, so `localhost` and `127.0.0.1` do not point to your computer. Start a public HTTPS tunnel to local port 8000 (for example, install Cloudflare Tunnel and run `cloudflared tunnel --url http://localhost:8000`), then copy the current HTTPS address it prints into `API_URL` in `main.py`, ending with `/api/v1/telemetry`. Keep the tunnel terminal open while demonstrating. Do not reuse an expired tunnel address.

Example format only: `https://YOUR-TUNNEL-HOST/api/v1/telemetry`.

## Run the simulator
1. Open this folder as a Wokwi MicroPython project.
2. Keep `diagram.json`, `ssd1306.py`, and `main.py` in the project.
3. Start the simulation. The serial console should print `Sent: 201` every five seconds.
4. Open the RoadSense dashboard → Live Monitoring. It polls Django every two seconds and displays the latest Wokwi values. The 3D view uses the same live values.

## Modes and controls
- Press the blue Wokwi button to switch AUTO/MANUAL.
- In MANUAL mode, turn the potentiometer to change the vibration input. In AUTO mode, the programmed sensor pattern advances automatically every five seconds.
- AUTO/MANUAL mode, vibration, calculated score, temperature, current, RPM and status are sent to Django.
- Green = normal; yellow = warning; red + buzzer = critical.

The API accepts the Wokwi classroom demo without a device key by default. For a public production deployment, add device authentication and restrict CORS/allowed hosts.
