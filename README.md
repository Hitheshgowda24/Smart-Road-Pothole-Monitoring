# RoadSense — Wokwi Live 3D Dashboard

A real-time IoT smart road damage monitoring system with Raspberry Pi Pico W, Django REST API, and an interactive 3D visualization dashboard.

The system demonstrates live telemetry streaming from Wokwi simulator to a React dashboard with a 3D road model that visualizes sensor data in real-time.

## What is implemented

- **Raspberry Pi Pico W MicroPython firmware** for Wokwi simulation with:
  - MPU6050 accelerometer (vibration sensing)
  - SSD1306 OLED display (status visualization)
  - Potentiometer (manual vibration control)
  - Mode button (AUTO/MANUAL switching)
  - Wi-Fi connectivity and HTTP telemetry posting
  
- **Django REST Framework backend** with:
  - SQLite for local development
  - Optional TiDB Cloud (MySQL-compatible) support
  - Device management and telemetry storage
  - Health monitoring endpoint
  - Admin interface
  - CORS-enabled API for cross-origin requests
  
- **React/TypeScript dashboard** featuring:
  - Live Dashboard with real-time telemetry display (2-second polling)
  - Interactive 3D Road Model visualization driven by actual sensor data
  - Reading History with filterable telemetry records
  - Alert notifications
  - No login required for classroom demonstration mode
  
- **Legacy FastAPI backend** (preserved as reference):
  - Advanced AI image detection with Ultralytics/YOLOv8
  - RDD2022 dataset training pipeline
  - Sensor fusion algorithms
  - Maintenance prediction with scikit-learn
  - Repair verification workflow
  - JWT authentication
  - PostgreSQL/SQLite support
  - Full OpenAPI documentation

## System Architecture

```mermaid
flowchart LR
  WOKWI[Raspberry Pi Pico W<br/>on Wokwi] -->|HTTPS POST| TUNNEL[Public Tunnel<br/>cloudflared]
  TUNNEL -->|HTTP| DJANGO[Django REST API<br/>Port 8000]
  DJANGO --> DB[(SQLite or<br/>TiDB Cloud)]
  DJANGO -->|Poll every 2s| REACT[React Dashboard<br/>Port 5173]
  REACT --> LIVE[Live Dashboard]
  REACT --> 3D[3D Road Model]
  REACT --> HISTORY[Reading History]
```

## Why Wokwi requires a tunnel

Wokwi runs remotely in the cloud, so it cannot access `localhost` or `127.0.0.1` directly. You must expose your local Django server using a public HTTPS tunnel (like Cloudflare Tunnel) and configure the tunnel URL in `wokwi/main.py`.

## Repository map

```text
backend_django/   Django project with settings, URL routing, and WSGI config
roads/            Django app for telemetry, devices, and analytics endpoints
backend/          Legacy FastAPI application with AI features (reference implementation)
ai_service/       Ultralytics vision models, fusion, severity, ML training tools
frontend/         React/TypeScript dashboard with 3D visualization
wokwi/            Raspberry Pi Pico W MicroPython project for Wokwi simulator
firmware/         Legacy ESP32 C++ firmware (reference)
docs/             Architecture, implementation plan, wiring, test documentation
scripts/          Validation, testing, and deployment automation
models/           Trained ML models (maintenance prediction, vision weights)
data/             Runtime data storage (not tracked in git)
```

## Prerequisites on Windows

**Required:**

- Python 3.11 or newer (Python 3.12+ recommended)
- Node.js 20 or newer
- Modern web browser
- PowerShell

**Optional:**

- Cloudflare Tunnel (`cloudflared`) or similar for Wokwi connection
- Docker Desktop for containerized deployment
- TiDB Cloud account for cloud database (or use local SQLite)

**Tested environment:**
- Python 3.15.2
- Node.js 24.11.1
- Windows PowerShell

## Quick Start (Easiest Path)

The fastest way to run RoadSense is using the automated startup script:

```powershell
# 1. Clone the repository
git clone https://github.com/YOUR-USERNAME/RoadSense.git
cd RoadSense

# 2. Set up Python environment
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-core.txt

# 3. Set up frontend
cd frontend
npm install
cd ..

# 4. Start everything
.\start-app.ps1
```

The script will:
- Run Django migrations automatically
- Start Django backend on port 8000
- Start React frontend on port 5173
- Open your browser to http://localhost:5173

**No login required** for the classroom demo dashboard.

## Manual Setup (Step-by-Step)

If you prefer to understand each step or customize the setup:

### 1. Python environment and backend

```powershell
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-core.txt
```

### 2. Database initialization

```powershell
# Run Django migrations
python backend\manage.py migrate

# Optional: Create admin user for Django admin interface
python backend\manage.py createsuperuser
```

### 3. Environment variables (optional)

For TiDB Cloud or custom configuration, create a `.env` file:

```powershell
Copy-Item .env.example .env
```

Edit `.env` and set:

```env
# For TiDB Cloud (MySQL-compatible)
DATABASE_URL=mysql://USER:PASSWORD@HOST:4000/roadsense?ssl=true

# Or use default SQLite (no configuration needed)
# DATABASE_URL=sqlite:///./backend_django/smart_road.sqlite3
```

**Note:** SQLite works out of the box with no configuration. Only set `DATABASE_URL` if you want to use TiDB Cloud or another database.

### 4. Start Django backend

```powershell
# Start on all interfaces (required for Wokwi tunnel connection)
python backend\manage.py runserver 0.0.0.0:8000
```

Access points:
- Health check: http://127.0.0.1:8000/health
- Django admin: http://127.0.0.1:8000/admin/
- API root: http://127.0.0.1:8000/api/v1/

### 5. Start React dashboard

In a **new terminal**:

```powershell
cd frontend
Copy-Item .env.example .env  # Optional: defaults work for local setup
npm install
npm run dev
```

Open http://localhost:5173 in your browser. The dashboard displays live telemetry and 3D visualization.

## Connecting Wokwi Simulator

### Why you need a tunnel

Wokwi runs remotely, so it **cannot** reach `localhost` or `127.0.0.1`. You must expose your Django server using a public HTTPS tunnel.

### Setup steps

**1. Keep Django running**

Ensure Django is started on `0.0.0.0:8000` (see step 4 above).

**2. Install and start Cloudflare Tunnel**

Download `cloudflared` from https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/

```powershell
# Start the tunnel (keep this running)
cloudflared tunnel --url http://localhost:8000
```

You'll see output like:
```
Your quick tunnel is available at: https://abc-def-123.trycloudflare.com
```

**3. Configure the tunnel URL in Wokwi firmware**

Open `wokwi/main.py` and update the `API_URL`:

```python
API_URL = "https://abc-def-123.trycloudflare.com/api/v1/telemetry"
```

Replace `abc-def-123.trycloudflare.com` with your actual tunnel URL. Keep `/api/v1/telemetry` at the end.

**4. Run the Wokwi simulation**

- Open https://wokwi.com in your browser
- Create a new Raspberry Pi Pico W project
- Upload the files from `wokwi/` directory:
  - `diagram.json` (circuit diagram)
  - `main.py` (MicroPython code with updated API_URL)
  - `ssd1306.py` (OLED driver)
  - `libraries.txt` (dependencies)
  - `wokwi.toml` (project config)
- Start the simulation
- Check the Serial Monitor (115200 baud) for `Sent: 201` every 5 seconds

**5. View live data in dashboard**

- Open http://localhost:5173
- Navigate to **Live Dashboard** or **3D Road Model**
- Data updates every 2 seconds automatically
- Press the blue button in Wokwi to toggle AUTO/MANUAL mode
- Turn the potentiometer to change vibration levels in MANUAL mode

### Wokwi Controls

| Control | Function |
|---------|----------|
| Blue button | Toggle between AUTO and MANUAL mode |
| Potentiometer | Adjust vibration intensity (MANUAL mode only) |
| Green LED | Normal condition |
| Yellow LED | Warning condition |
| Red LED + Buzzer | Critical condition |
| OLED Display | Shows current status, mode, and sensor readings |

### Troubleshooting Wokwi

- **"Sent: 400" or "Sent: 404"**: Check the API_URL format ends with `/api/v1/telemetry`
- **"Connection failed"**: Verify tunnel is running and URL is correct
- **"Sent: 500"**: Check Django terminal for error messages
- **Dashboard shows no data**: Wait 2 seconds for polling, check Django is receiving POST requests
- **Tunnel expired**: Cloudflare tunnels expire after inactivity - restart `cloudflared`

See [`wokwi/README.md`](wokwi/README.md) for detailed troubleshooting.

## Dashboard Features

### Live Dashboard
- Real-time telemetry display (2-second polling)
- Current vibration, temperature, RPM, and current readings
- Status indicator (Normal/Warning/Critical)
- Mode display (AUTO/MANUAL)
- Anomaly score visualization

### 3D Road Model
- Interactive Three.js 3D visualization
- Road surface responds to actual vibration data from Wokwi
- Real-time deformation based on sensor readings
- Camera controls (rotate, zoom, pan)
- Synchronized with live telemetry

### Reading History
- Searchable telemetry records table
- Timestamp, device, sensor readings
- Filter by date range and device
- Export capabilities

### Alerts
- System notifications
- Critical condition alerts
- Maintenance reminders

## Legacy FastAPI Backend (Advanced Features)

The repository includes a legacy FastAPI implementation in `backend/app/` with advanced AI features:

- YOLOv8 road damage detection (RDD2022 dataset)
- Sensor fusion algorithms
- Maintenance prediction ML models
- Repair verification workflow
- JWT authentication
- PostgreSQL support
- Full OpenAPI/Swagger documentation

To use the FastAPI backend instead of Django:

```powershell
# Install full AI stack
python -m pip install -r requirements.txt

# Set environment variables
$env:JWT_SECRET = "replace-with-32-random-characters"
$env:API_KEY_PEPPER = "replace-with-another-secret"
$env:DATABASE_URL = "sqlite:///./backend/smart_road.db"

# Run migrations
python -m alembic -c backend\alembic.ini upgrade head

# Start FastAPI
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

Access OpenAPI docs at http://127.0.0.1:8000/docs

See `backend/DJANGO_MIGRATION.md` for details on the backend architecture.

## Docker Deployment

Deploy the complete stack with Docker Compose (requires Docker Desktop):

```powershell
# 1. Create environment file
Copy-Item .env.example .env

# 2. Edit .env and set required secrets:
# POSTGRES_PASSWORD=your-secure-password
# JWT_SECRET=your-jwt-secret-32-chars-min
# API_KEY_PEPPER=your-pepper-secret
# AI_SERVICE_KEY=your-ai-service-key

# 3. Start all services
docker compose up --build
```

Services:
- **Frontend**: http://localhost:8080
- **Backend API**: http://localhost:8000
- **AI Service**: http://localhost:8100
- **PostgreSQL**: Internal on port 5432

The Docker setup includes:
- PostgreSQL 17 database with persistent volume
- FastAPI backend with Alembic migrations
- Optional AI service for image detection
- Nginx reverse proxy for frontend
- Persistent upload storage

Stop services:
```powershell
docker compose down
```

Remove all data (including database):
```powershell
docker compose down -v
```

## API Endpoints (Django Backend)

The Django REST API provides the following endpoints:

### Public Endpoints
- `GET /health` - Service health check
- `GET /api/v1/health` - API health check with database status

### Authentication (FastAPI legacy only)
- `POST /api/v1/auth/token` - Get JWT access token
- `GET /api/v1/auth/me` - Get current user info

### Device Management
- `GET /api/v1/devices` - List all devices
- `POST /api/v1/devices` - Register new device
- `GET /api/v1/devices/{id}` - Get device details

### Telemetry
- `GET /api/v1/telemetry` - Retrieve telemetry history
- `POST /api/v1/telemetry` - Submit telemetry data (from Wokwi)

### Analytics
- `GET /api/v1/analytics` - Get analytics summary

The Django implementation focuses on core telemetry features for the live dashboard. Advanced features (image detection, repair verification, maintenance predictions) are available in the FastAPI backend.

## Testing and Validation

Run validation checks:

```powershell
# Backend syntax and tests
python -m compileall -q backend backend_django roads ai_service scripts
python -m pytest backend\tests -q

# Frontend type checking and build
cd frontend
npm run typecheck
npm run build
cd ..

# Project structure validation
python scripts\validate_project.py
```

## TiDB Cloud Configuration

To use TiDB Cloud (MySQL-compatible distributed database):

1. Create a TiDB Serverless cluster at https://tidbcloud.com
2. Get your connection string from the cluster dashboard
3. Set the `DATABASE_URL` environment variable:

```powershell
$env:DATABASE_URL = "mysql://USER:PASSWORD@HOST:4000/roadsense?ssl_ca=/path/to/ca.pem"
```

Or add to `.env`:
```env
DATABASE_URL=mysql://USER:PASSWORD@HOST:4000/roadsense?ssl=true
```

4. Run migrations:
```powershell
python backend\manage.py migrate
```

**Note:** TiDB requires SSL/TLS connections for security. Use the CA certificate provided by your TiDB cluster or `?ssl=true` parameter.

## Project Structure Details

```
RoadSense/
├── backend_django/          # Django project root
│   ├── settings.py          # Django settings (database, CORS, etc.)
│   ├── urls.py              # URL routing
│   └── manage.py            # Django management CLI
├── roads/                   # Django app for telemetry
│   ├── models.py            # Device, Telemetry models
│   ├── views.py             # API views
│   ├── serializers.py       # DRF serializers
│   └── migrations/          # Database migrations
├── backend/                 # Legacy FastAPI backend
│   └── app/                 # FastAPI application
├── ai_service/              # AI/ML services
│   ├── vision.py            # YOLOv8 detection
│   ├── fusion.py            # Sensor fusion
│   └── training/            # Model training scripts
├── frontend/                # React dashboard
│   └── src/
│       ├── components/      # React components
│       ├── pages/           # Page components
│       └── api/             # API client
├── wokwi/                   # Wokwi Pico W project
│   ├── main.py              # MicroPython firmware
│   ├── diagram.json         # Circuit diagram
│   └── ssd1306.py           # OLED driver
├── docs/                    # Documentation
├── scripts/                 # Automation scripts
└── models/                  # Trained ML models
```

## Key Technologies

**Backend:**
- Django 5.x + Django REST Framework
- FastAPI (legacy advanced features)
- SQLite / PostgreSQL / TiDB Cloud
- Python 3.11+

**Frontend:**
- React 19 + TypeScript
- Three.js (3D visualization)
- Vite build tool
- Tailwind CSS (styling)

**IoT/Embedded:**
- Raspberry Pi Pico W
- MicroPython
- Wokwi simulator
- MPU6050 accelerometer
- SSD1306 OLED display

**AI/ML (Legacy Backend):**
- Ultralytics YOLOv8
- scikit-learn
- RDD2022 dataset support

## Security Notes

**For classroom/demo use:**
- Django accepts Wokwi telemetry without authentication
- CORS is enabled for `localhost` development
- No login required for dashboard access

**For production deployment:**
- Add device API key authentication
- Enable JWT authentication for dashboard
- Restrict CORS origins
- Use HTTPS/TLS for all connections
- Validate TiDB SSL certificates
- Never commit secrets to git
- Change all default credentials

## Troubleshooting

### Backend won't start
- Check Python version: `python --version` (need 3.11+)
- Verify migrations: `python backend\manage.py migrate`
- Check port 8000 isn't in use: `Get-NetTCPConnection -LocalPort 8000`

### Frontend build errors
- Check Node.js version: `node --version` (need 20+)
- Clear node_modules: `Remove-Item -Recurse frontend\node_modules; cd frontend; npm install`
- Check backend is running on port 8000

### Wokwi connection fails
- Verify tunnel is running and URL is correct
- Check API_URL ends with `/api/v1/telemetry`
- Ensure Django is listening on `0.0.0.0:8000`, not `127.0.0.1:8000`
- Look for POST requests in Django console

### Dashboard shows no data
- Wait 2 seconds for first poll
- Check browser console for errors (F12)
- Verify backend returns data: http://127.0.0.1:8000/api/v1/telemetry
- Confirm Wokwi shows "Sent: 201" in Serial Monitor

### Database errors
- Delete old database: `Remove-Item backend_django\smart_road.sqlite3`
- Run migrations again: `python backend\manage.py migrate`
- For TiDB: check connection string and SSL settings

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Make your changes with clear commit messages
4. Test locally before submitting
5. Submit a pull request with description of changes

## Documentation

- [Quick Start Guide](START_HERE.txt) - Fastest way to run the project
- [Wokwi Setup](wokwi/README.md) - Detailed Wokwi connection guide
- [Frontend Documentation](frontend/README.md) - React dashboard details
- [Django Migration Notes](backend/DJANGO_MIGRATION.md) - Backend architecture
- [Architecture Diagrams](docs/architecture/DIAGRAMS.md) - System diagrams
- [Implementation Plan](docs/IMPLEMENTATION_PLAN.md) - Development roadmap

## Demo Video and Screenshots

*(Add your demo video and screenshots here when uploading to GitHub)*

## License

This project is provided as-is for educational and demonstration purposes. Add an appropriate open-source license before public distribution.

## Acknowledgments

- **Wokwi** - Online electronics simulator
- **RDD2022 Dataset** - Road damage detection dataset
- **Ultralytics** - YOLOv8 implementation
- **TiDB Cloud** - Distributed SQL database
- **OpenStreetMap** - Map tiles and data
- **Cloudflare** - Tunnel service for Wokwi connectivity

## References and Citations

Content based on web sources was rephrased for compliance with licensing restrictions.

- RDD2022 Dataset: [Arya et al., 2022](https://arxiv.org/abs/2209.08538)
- Ultralytics YOLOv8: [Training documentation](https://docs.ultralytics.com/modes/train)
- Django REST Framework: [Official documentation](https://www.django-rest-framework.org/)
- Wokwi Documentation: [Raspberry Pi Pico W](https://docs.wokwi.com/parts/wokwi-pi-pico-w)
- TiDB Cloud: [MySQL compatibility](https://docs.pingcap.com/tidbcloud/)

---

**Made with ❤️ for IoT and Smart Infrastructure**

For questions or issues, please open a GitHub issue or contact the maintainers.
