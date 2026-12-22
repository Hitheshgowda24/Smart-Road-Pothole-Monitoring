# Smart Road Monitoring: Implementation Plan

## Scope and acceptance criteria

The repository will deliver one locally runnable system with four integrated parts:

1. Three logical ESP32 monitoring nodes and a Wokwi circuit/firmware project.
2. A FastAPI cloud backend with authentication, persistence, telemetry ingestion, analytics, reports, and repair workflows.
3. An AI package with a real Ultralytics inference adapter, RDD2022 conversion/training/evaluation scripts, deterministic sensor fusion, and a scikit-learn maintenance model pipeline.
4. A React/TypeScript dashboard with live monitoring, upload/detection, map, history, maintenance, repair, alerts, and reports.

A feature is considered complete only when its implementation, configuration, and local execution instructions exist and relevant automated checks pass. Model quality will only be reported from generated evaluation artifacts. The system will identify all seeded/demo observations as simulated.

## Environment findings

- Workspace was empty and was not a Git repository.
- Windows 11 / PowerShell 5.1.
- Python 3.15.2 is installed. The project will declare Python 3.11–3.15 compatibility, but Python 3.12 is the recommended reproducible ML environment because third-party PyTorch/Ultralytics wheel availability can lag new Python releases.
- Node.js 24.11.1 and npm 11.6.2 are installed.
- Docker and Arduino CLI are not installed. Docker files will be supplied as an optional path, while native PowerShell commands remain the primary path.
- FastAPI, SQLAlchemy, Pydantic, and pytest exist globally. Project dependencies will use an isolated virtual environment.

## Architecture decisions

- **Transport:** HTTP is the default Wokwi-to-cloud transport because it works with Wokwi Wi-Fi and is easy to demonstrate. An optional MQTT bridge uses the same telemetry service.
- **Backend:** FastAPI + SQLAlchemy 2, SQLite by default and PostgreSQL via `DATABASE_URL`. A single API process hosts uploaded/annotated images for local operation.
- **Security:** short-lived JWT bearer tokens for people; per-device API keys stored as hashes for telemetry. Development credentials are seeded only when explicitly enabled.
- **AI boundary:** AI modules live in `ai_service` and are called by the backend through typed service adapters. They can later be deployed as a separate process without changing API contracts.
- **Vision truthfulness:** inference returns `model_unavailable` until RDD weights are configured. No random detections or COCO classes are relabelled as road damage.
- **Fusion:** interpretable weighted evidence with speed-aware vibration normalization and repeated-observation support. It returns vision-only, sensor-only, and fused scores.
- **Maintenance:** an explicit rule baseline always works. The ML predictor is used only if a persisted, versioned scikit-learn model is present; the API labels which method produced each prediction.
- **UI:** React, TypeScript, Vite, Leaflet/OpenStreetMap, Recharts, and CSS design tokens. API-derived statistics replace hardcoded dashboard totals.
- **Reports:** server-generated CSV and PDF files from current database records.
- **IoT Level 4 rationale:** multiple independently identified sensing nodes perform local acquisition/basic anomaly calculation, send streams directly to shared cloud storage and analytics, and are observed through one cloud-hosted application. There is no coordinator node masquerading as a Level 4 requirement.

## Repository structure

```text
smart-road-monitoring/
├── ai_service/                 # detection, fusion, severity, prediction, training
├── backend/
│   ├── app/                    # API, domain services, ORM, schemas, security
│   └── tests/                  # API and service tests
├── firmware/
│   ├── common/                 # shared firmware and configuration guide
│   └── node_001..003/          # node profiles
├── frontend/                   # React/TypeScript dashboard
├── wokwi/                      # complete circuit and Wokwi configuration
├── docs/
│   ├── architecture/           # Mermaid architecture/data-flow/UML/ER diagrams
│   ├── research/               # report chapters and research transparency
│   └── testing/                # scenarios, protocols, generated result guidance
├── scripts/                    # seed, simulate, train, package, and smoke-test scripts
├── data/                       # local runtime data, ignored except metadata/readmes
├── docker-compose.yml          # optional PostgreSQL and app deployment
├── .env.example
├── requirements*.txt
└── README.md
```

## Phased execution

### Phase 1: Requirements and research analysis

- Record research gap, claims policy, threat boundaries, functional requirements, and sources.
- Define measurable comparisons for vision-only, sensor-only, and fused decisions.
- Verify current Wokwi, FastAPI, Ultralytics, and RDD2022 source material.

**Verification:** documentation includes source links and does not contain invented metrics or citations.

### Phase 2: Architecture and database design

- Create component, data-flow, use-case, activity, sequence, and ER diagrams.
- Define normalized entities, enums, relationships, indexes, timestamps, and idempotency keys.
- Configure SQLite/PostgreSQL and schema initialization.

**Verification:** import all ORM models, create a temporary database, and inspect required tables.

### Phase 3: Wokwi firmware and simulation

- Wire ESP32, MPU6050, HC-SR04, SSD1306, three LEDs, buzzer, potentiometer, and mode button.
- Implement acquisition, calibration, local anomaly score, JSON telemetry, NTP timestamping, HTTP authentication, retries, status display, and alarms.
- Define three node profiles without pretending camera/GPS hardware exists.

**Verification:** static firmware configuration check; Wokwi compile/run remains a documented manual check because Arduino CLI is absent.

### Phase 4: Backend and database

- Implement auth, devices, telemetry, segments/history, detections/uploads, maintenance, repairs, alerts, analytics, and reports.
- Enforce upload type/size controls, role checks, timestamp windows, and telemetry idempotency.
- Add simulator seed and ingestion scripts.

**Verification:** pytest API/service suite and an end-to-end HTTP smoke test.

### Phase 5: AI road-damage detection

- Implement Ultralytics adapter for D00/D10/D20/D40 weights, image annotation, and model metadata.
- Add RDD2022 XML-to-YOLO conversion, dataset configuration, training, and evaluation scripts.
- Persist detections only from actual model output.

**Verification:** adapter tests cover unavailable-model and mocked-real-output paths; scripts expose `--help` and validate dataset structure.

### Phase 6: Sensor fusion and severity

- Normalize acceleration relative to gravity, gyro magnitude, speed context, repeated observations, and visual confidence.
- Produce component scores, fused confidence, explanation, and severity.
- Handle missing modalities without treating missing evidence as negative evidence.

**Verification:** deterministic tests for all requested modality conflicts and boundary values.

### Phase 7: Predictive maintenance

- Implement documented rule baseline.
- Build scikit-learn preprocessing + RandomForest pipeline, grouped split/evaluation, model card, versioned persistence, and API prediction.
- Supply a clearly labelled synthetic-data generator for software demonstration only. It must not be presented as real validation.

**Verification:** train on test fixtures, reload artifact, reproduce predictions, and emit confusion matrix/precision/recall/F1 with provenance labels.

### Phase 8: Frontend dashboard and maps

- Build authenticated layout and the eight requested pages.
- Connect every metric, table, filter, chart, upload, maintenance action, verification action, and download to APIs.
- Show simulation/model availability badges, loading/error/empty states, and responsive navigation.

**Verification:** TypeScript check, production build, and component/API contract smoke checks.

### Phase 9: End-to-end integration

- Seed users, nodes, segments, and labelled simulated observations.
- Run node simulator through the real telemetry endpoint.
- Confirm dashboard APIs, analytics, map data, maintenance workflow, report downloads, and repair comparison.

**Verification:** scripted fresh-database end-to-end run.

### Phase 10: Testing and debugging

- Implement the eleven requested scenarios.
- Record API timing and telemetry delivery from local test runs.
- Provide evaluation commands for mAP and fusion confusion matrices; never invent unavailable real-world results.

**Verification:** backend tests, AI tests, frontend build, security checks, and packaged smoke test pass.

### Phase 11: Documentation and delivery

- Complete dissertation-style documentation, API guide, Wokwi guide, Windows execution guide, limitations, future work, and references.
- Generate a ZIP using a reproducible PowerShell script, excluding secrets, virtual environments, node modules, runtime DBs, datasets, and proprietary model weights.

**Verification:** follow README commands from a clean configuration where the environment permits; list any external/manual validation that could not run locally.

## Known constraints and transparent fallbacks

- RDD2022 is large and training is compute-intensive. The repository will include a complete pipeline, but this session will not claim training unless weights and generated metrics actually exist.
- Wokwi does not provide native camera/GPS simulation for this design. Images enter through the web API and GPS is configuration data.
- Wokwi cannot reach a private `localhost` backend directly. The guide will use a user-supplied HTTPS tunnel URL or a deployed endpoint and will explain API-key configuration.
- Without Docker, PostgreSQL integration can be configured but only SQLite can be locally exercised here.
- Without Arduino CLI, Wokwi browser/extension execution is the firmware validation route.

## Source basis

- Wokwi project configuration: https://docs.wokwi.com/vscode/project-config
- Wokwi ESP32 Wi-Fi: https://docs.wokwi.com/guides/esp32-wifi
- Wokwi supported hardware: https://docs.wokwi.com/getting-started/supported-hardware
- Wokwi diagram format: https://docs.wokwi.com/diagram-format
- Wokwi SSD1306 reference: https://docs.wokwi.com/parts/board-ssd1306
- Wokwi HC-SR04 reference: https://docs.wokwi.com/parts/wokwi-hc-sr04
- RDD2022 paper/preprint: https://arxiv.org/abs/2209.08538
- Ultralytics train mode: https://docs.ultralytics.com/modes/train
- Ultralytics dataset format: https://docs.ultralytics.com/datasets/detect
- FastAPI OAuth2/JWT guide: https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/

Content based on web sources was rephrased for compliance with licensing restrictions.
