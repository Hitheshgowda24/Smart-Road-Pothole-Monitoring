# AIoT-Based Smart Road Damage Detection, Multi-Sensor Severity Assessment, and Predictive Maintenance System

> **Evidence notice.** The implementation, automated checks, and generated software artifacts described here exist in this repository. Wokwi runtime behavior, RDD2022 training, object-detection accuracy, and real-road performance were not executed where explicitly stated. Simulated telemetry and synthetic maintenance data are labelled and are not field evidence. Web material is paraphrased for compliance with licensing restrictions.

## 1. Abstract

This project implements an IoT Level 4 road-monitoring platform that combines independently identified ESP32 sensor nodes, image-based road-damage detection, interpretable sensor fusion, deterioration history, maintenance prioritization, and repair verification. Three logical Wokwi nodes represent normal, high-vibration pothole, and moderate-vibration crack conditions. Each node reads an MPU6050 and HC-SR04, calculates a local anomaly score, displays status on an SSD1306, controls warning outputs, and sends authenticated, timestamped, idempotent telemetry.

A FastAPI cloud application stores telemetry and domain workflows in SQLite or PostgreSQL through SQLAlchemy. It provides JWT user access, hashed device credentials, secure image uploads, Ultralytics inference integration, fusion/severity services, rule and RandomForest maintenance prediction, alerts, repair comparison, analytics, and CSV/PDF reports. A React/TypeScript dashboard presents live nodes, charts, Leaflet/OpenStreetMap data, image results, maintenance workflows, and reports.

The vision adapter never maps unrelated pretrained classes to road damage. It reports `model_unavailable` until compatible D00/D10/D20/D40 weights are configured. The included RandomForest artifact proves training and persistence using explicitly synthetic data; it does not establish real-world accuracy. Automated backend, AI, frontend, migration, and end-to-end checks passed, while Wokwi runtime and real RDD2022 evaluation remain documented manual/external steps.

## 2. Introduction

Road inspection based only on periodic manual surveys can delay detection and produce sparse history. Camera-only systems provide visible class evidence but lack vehicle-motion context. Vibration-only systems can detect unusual movement but cannot identify whether the cause is a pothole, crack, braking event, speed bump, suspension response, or sensor mounting. A useful platform must preserve raw evidence, provenance, uncertainty, and workflow state instead of reducing every vibration to a pothole report.

This project treats road monitoring as an evidence pipeline. Edge nodes acquire and pre-process sensor data. The cloud authenticates and stores observations. A vision service processes user-uploaded images. Fusion combines available modalities without treating missing evidence as negative evidence. History and maintenance services support prioritization and post-repair review. The dashboard exposes the method and simulation status behind each result.

## 3. Problem Statement

A practical smart-road system must answer five questions: which device observed an event, where and when it occurred, what raw evidence supports it, how the severity/priority was calculated, and whether a repair improved the observed condition. Existing demonstrations often answer only one or two. They may use one threshold, one node, hardcoded dashboard values, random AI outputs, or unlabelled simulated data.

The engineering problem is to build a locally runnable, multi-node system with secure ingestion, normalized storage, real model interfaces, explainable fusion, lifecycle workflows, and testable contracts. The research problem is to evaluate whether synchronized visual and sensor evidence can reduce modality-specific false decisions compared with vision-only and sensor-only approaches. The latter requires labelled paired data and is not settled by software scenario tests.

## 4. Objectives

1. Implement at least three independently identifiable IoT monitoring nodes.
2. Acquire acceleration, gyroscope, distance, speed context, time, and simulated location with explicit provenance.
3. Support secure HTTP telemetry, retries, heartbeat, idempotency, timestamp validation, and offline detection.
4. Detect RDD2022 classes D00, D10, D20, and D40 only through compatible Ultralytics weights.
5. Calculate vision-only, sensor-only, and fused scores with an explanation of the evidence used.
6. Store repeated observations and show condition history and progression.
7. distinguish an always-available rule baseline from an optional trained RandomForest maintenance model.
8. Manage alerts, maintenance requests, and evidence-based repair verification.
9. Provide an authenticated, responsive dashboard, interactive map, charts, and downloadable reports.
10. Supply reproducible tests, migration, local/Docker setup, architecture diagrams, and research documentation.

## 5. Existing System

Published and open-source road-damage work commonly uses object detectors over vehicle or phone imagery. RDD2022 supplies multinational labelled images and the D00/D10/D20/D40 damage taxonomy. Other approaches use accelerometers and GPS to locate abrupt vertical motion, while IoT prototypes send sensor thresholds to cloud dashboards. Maintenance systems often rank observations by manually weighted severity or use historical condition data for prediction.

These are valid building blocks. This project does not claim that all existing systems share the same weaknesses, nor does it claim a new object-detection architecture. It integrates established components around transparent provenance and multimodal evaluation.

## 6. Limitations of Existing Approaches

- Vision can be affected by lighting, viewpoint, occlusion, weather, road texture, domain shift, and class imbalance.
- Sensor anomalies depend on vehicle speed, suspension, mounting, manoeuvres, and sensor calibration.
- GPS-only grouping can merge nearby lanes or split one defect because of location error.
- One-time observations cannot show deterioration, repair, or repeated exposure.
- A rule score is interpretable but may encode unvalidated assumptions.
- An ML score can hide leakage or poor provenance if segment/event grouping is ignored.
- Dashboards with hardcoded values demonstrate layout rather than system behavior.
- Automatically calling any lower post-repair score “verified” overstates the evidence.

## 7. Proposed System

The system has four integrated layers:

- **Edge:** ESP32, MPU6050, HC-SR04, local anomaly algorithm, display/alarms, NTP, and HTTP.
- **Cloud application:** FastAPI, authentication, ingestion, SQLAlchemy persistence, analytics, workflow, and reports.
- **AI services:** Ultralytics adapter, RDD conversion/training/evaluation, fusion/severity, and maintenance prediction.
- **Presentation:** React/TypeScript pages, Recharts, Leaflet/OpenStreetMap, forms, filters, and downloadable evidence.

The default local database is SQLite. `DATABASE_URL` enables PostgreSQL. HTTP is the default device transport because Wokwi supports outbound Wi-Fi and it provides a straightforward demonstration contract. The service boundary allows an MQTT adapter to reuse the same ingestion logic later.

## 8. Research Gap

The addressed gap is a reproducible method for linking multimodal road evidence to repeated segment history and maintenance outcomes without hiding missing modalities or simulation provenance. The system supports the experiment but does not pre-claim its result. A valid fusion study must synchronize images and sensors, use one ground-truth event definition, group related traversals into one split, and compare all three approaches on the same held-out observations.

The second gap is repair evidence. Maintenance closure alone does not prove the road condition changed. The project stores before/after image IDs, requires real persisted detections for automated comparison, applies absolute and relative improvement thresholds, checks residual damage, and returns manual inspection when evidence is weak or incomplete.

## 9. Novel Contributions

- Speed-aware multi-sensor evidence that does not label every vibration as damage.
- Explicit component scores for vision-only, sensor-only, and fused decisions.
- Neutral handling of a missing modality rather than assigning it zero confidence.
- Repeated-observation support and segment-level history for deterioration analysis.
- Side-by-side rule-baseline and versioned RandomForest maintenance methods.
- Four conservative repair outcomes rather than binary success from any lower score.
- End-to-end simulation provenance through telemetry, predictions, UI badges, and reports.
- A truthful vision boundary that refuses to invent RDD detections when weights are absent.
- Three direct-to-cloud nodes with no fictitious coordinator, GPS receiver, or camera hardware.

## 10. Literature and Technology Review

RDD2022 contains road images gathered across multiple countries and supports automatic road-damage research. The project uses its four target classes and provides conversion/training/evaluation scripts, but the dataset and trained weights are not redistributed. Ultralytics documents custom dataset configuration, pretrained-weight fine-tuning, training, prediction, and validation. The project uses those public interfaces through a lazy adapter.

Wokwi documents ESP32 simulation, virtual Wi-Fi, project configuration, diagram format, SSD1306, and HC-SR04 parts. Those references inform the checked-in circuit and network method. FastAPI's security documentation informs the OAuth2 password/JWT interface. SQLAlchemy and Alembic provide ORM and migration support. React, Leaflet, Recharts, and OpenStreetMap support the web interface.

Sensor fusion in this implementation is deliberately interpretable. It is a baseline for evaluation, not a novel probabilistic estimator. The RandomForest is also a documented baseline. Model selection should be revisited only after representative labelled history exists.

## 11. IoT Level 4 Architecture

Each ESP32 profile has a unique device identity, secret, road segment, state, and static demonstration coordinate. It performs local acquisition and basic anomaly analysis, then communicates directly to shared cloud storage and analytics. The centralized application observes multiple streams and supports cross-node history and maintenance decisions. No edge node coordinates another node.

This satisfies the Level 4 pattern used by the project because it combines multiple independent sensing nodes, local processing, cloud persistence/analysis, and a cloud application. It is not labelled Level 4 merely because a cloud URL exists. The responsibility and data-flow diagrams are in `docs/architecture/DIAGRAMS.md`.

## 12. Hardware Requirements

### Simulated hardware

- ESP32 DevKit V1.
- MPU6050 accelerometer/gyroscope on I2C GPIO21/22.
- SSD1306 OLED at address `0x3C` on the same I2C bus.
- HC-SR04 on GPIO5 trigger and GPIO34 echo through a 1 kΩ/2 kΩ divider.
- Potentiometer on ADC1 GPIO35.
- Active-low mode button on GPIO33.
- Green, yellow, and red LEDs on GPIO25/26/27 through 220 Ω resistors.
- Buzzer on GPIO13.

A physical deployment would additionally require suitable power protection, enclosure, mounting, automotive electrical protection, secure provisioning, calibrated speed/location sources, and environmental validation. Camera and GPS hardware are not present in Wokwi.

## 13. Software Requirements

- Windows PowerShell and VS Code/Kiro.
- Python 3.11+; Python 3.12 recommended for broad PyTorch wheel support.
- FastAPI, Uvicorn, SQLAlchemy, Pydantic, Alembic, psycopg, and httpx.
- Optional Ultralytics/PyTorch/OpenCV stack and scikit-learn/joblib.
- Node.js 20+ and npm.
- React 19, TypeScript, Vite, Leaflet, Recharts, and lucide-react.
- Wokwi browser or extension; Arduino CLI is optional.
- Docker Desktop is optional for the PostgreSQL/Nginx deployment.

All dependencies and PowerShell commands are listed in the root `README.md`.

## 14. Wokwi Simulation Procedure

1. Open/import the `wokwi/` project.
2. Configure `API_URL` to an authorized reachable endpoint and set the node's backend-issued key.
3. Use `Wokwi-GUEST`; hosted Wokwi cannot call a private localhost service.
4. Start Serial at 115200 and keep the MPU stationary during calibration.
5. Exercise the potentiometer bands and button modes.
6. Move the MPU6050 and adjust HC-SR04 distance to vary sensor evidence.
7. Verify top-level backend fields, UTC `observed_at`, `simulated: true`, and `X-API-Key`.
8. Interrupt the endpoint and confirm retry/backoff and local communication warning.
9. Run separate instances for NODE_001, NODE_002, and NODE_003 with distinct keys.

The firmware converts MPU acceleration from m/s² to g and gyroscope values from rad/s to degrees/second for the API. Static latitude/longitude metadata is labelled `static_configuration`. The exact wiring and manual checks are in `docs/WIRING.md` and `wokwi/README.md`.

## 15. System Methodology

The development method used incremental verification:

1. define truth boundaries and research questions;
2. design Level 4 components and normalized data entities;
3. implement firmware and Wokwi artifacts;
4. implement authenticated ingestion and workflows;
5. implement actual-model vision interfaces and dataset tools;
6. implement deterministic fusion/severity;
7. implement rule and RandomForest maintenance methods;
8. connect a typed dashboard to real API routes;
9. seed only labelled simulation records;
10. run unit, API-contract, migration, static, build, and fresh-database smoke checks;
11. package source while excluding secrets, private data, and RDD weights.

A field experiment must control vehicle, mounting, speed range, traversal identity, road/event labels, weather, and split strategy. Software completion is not a substitute for that protocol.

## 16. Algorithms

### Edge anomaly score

Let `v` be normalized acceleration-magnitude deviation, `r` normalized angular-rate deviation, and `q` normalized HC-SR04 distance deviation. The demonstrative edge score is:

`S_edge = 0.65v + 0.20r + 0.15q`

The potentiometer/mode control provides an explicit demonstration floor of 0.15, 0.58, or 0.90. The output is `max(S_edge, floor)`. This is a scenario generator, not a learned road classifier.

### Cloud fusion

The fusion service derives acceleration and gyroscope magnitudes, normalizes motion relative to speed context, combines repeated-observation support, and reports separate vision, sensor, and fused values. Weights are re-normalized when a modality is missing. Severity uses stable score thresholds and an explanation lists the evidence used.

### Maintenance baseline and model

The baseline combines bounded mean/max fused scores, 30-day detection count, repeat count, and days since maintenance. It returns low, moderate, high, or critical risk and an action. The RandomForest pipeline uses the same fixed feature contract, grouped splitting by segment group, a persisted version, model card, and probability-based risk level. API responses identify `rule_baseline` or `random_forest`.

### Repair comparison

Automated verification requires both image records and persisted real-model detections. The service evaluates original evidence strength, absolute/relative score reduction, and residual score. Weak, missing, or ambiguous evidence returns `manual_inspection_required`. Other outcomes are `repair_verified`, `partially_improved`, or `damage_still_detected`.

## 17. Database Design

The database contains users, road segments, devices, telemetry, image assets, detections, maintenance predictions, maintenance requests, repair verifications, alerts, and activity logs. Foreign keys retain identity and workflow relationships. Important indexes cover device UID, segment/time, severity, status, and creation time. `(device_id, idempotency_key)` is unique.

Images are stored as files under a configurable upload directory; the database stores generated paths, hash, size, MIME type, state, and model metadata. Detection rows store real bounding boxes, class, confidence, modality scores, severity, explanation, and `is_real_model_output`. Unnecessary duplicate raw blobs are avoided.

Alembic provides an initial migration for SQLite/PostgreSQL-compatible schema creation. The exact ER diagram is in `docs/architecture/DIAGRAMS.md`.

## 18. API Documentation

FastAPI serves Swagger at `/docs`, ReDoc at `/redoc`, and health at `/health`. Versioned groups under `/api/v1` cover:

- `/auth`: token, current user, and authorized user creation;
- `/devices` and `/segments`: inventory, registration, and heartbeat;
- `/telemetry`: authenticated idempotent ingestion and user history;
- `/detections`: image upload, actual-model inference, and history;
- `/maintenance`: predictions and request lifecycle;
- `/repairs`: server-calculated before/after verification;
- `/alerts`: listing and acknowledgement;
- `/analytics`: summary, segment, and activity views;
- `/reports`: telemetry CSV and summary PDF.

Human routes use short-lived bearer JWTs. Devices use `X-API-Key`; the credential contains UID and random secret, while only a keyed hash is stored. Uploads accept JPEG/PNG/WebP, inspect signatures, limit size, and generate storage names. CORS uses a configurable allowlist and exposes report filenames.

## 19. Testing Methodology

Tests cover security primitives, telemetry validation/idempotency, CORS, browser-facing contracts, analytics, reports, maintenance transitions, all repair outcomes, fusion boundaries, severity, unavailable/model-output vision paths, synthetic generation, and model persistence. A fresh-database smoke test initializes the opt-in demonstration dataset, signs in, queries all core resources, creates maintenance work, and validates PDF/CSV bytes.

Frontend validation uses TypeScript and a production Vite build. Static validation parses Wokwi JSON/TOML and profiles. The Alembic migration was applied to a temporary database and table names inspected. The eleven requested scenarios and the evaluation protocol are recorded in `docs/testing/TEST_PLAN_AND_RESULTS.md`.

Real object-detection metrics require held-out RDD data. Fusion improvement requires synchronized labelled modality data. API latency and delivery success require a named workload. Wokwi runtime requires a simulator run. None can be inferred from unit-test pass counts.

## 20. Results and Discussion

On the inspected Windows environment, 27 backend/AI tests passed with scikit-learn installed. The only warning came from the installed Starlette test-client compatibility layer. The fresh seeded smoke test verified 3 devices, 3 road segments, 36 simulated telemetry records, 3 predictions, maintenance request creation, analytics, CSV, and PDF. The initial Alembic migration created all 11 domain tables. Static validation found the required files, 15 Wokwi parts, 31 connections, and three unique profiles. Frontend type checking and production build passed; the runtime dependency audit reported no vulnerabilities at execution time.

A deterministic synthetic maintenance dataset was used to execute model training, grouped evaluation, persistence, and reload. Its artifact and model card are included and clearly marked synthetic. Those metrics show software behavior only. They do not estimate real maintenance-prediction quality.

No RDD2022 weights were trained in this environment, so object-detection mAP, precision, recall, and F1 are unavailable. The absence is represented operationally: image upload returns `model_unavailable` and no fake detections are stored. The firmware compiled successfully with Arduino CLI 1.6.0 and ESP32 core 3.3.5; Wokwi electrical behavior and network delivery remain manual because no Wokwi CI token was configured. Docker/PostgreSQL configuration exists but SQLite was the locally executed database.

The results support the claim that the components and contracts integrate in software. They do not support claims of field accuracy, sensor-fusion superiority, Wokwi runtime success, or production readiness.

## 21. Limitations

- No field road study, calibrated mount, or physical ESP32 validation was performed.
- Wokwi abstracts power, noise, timing, RF, mechanics, and weather.
- Static coordinates are not GPS observations; speed is simulated.
- The HC-SR04 interpretation is installation-dependent.
- The edge and cloud fusion thresholds are baseline engineering choices.
- No RDD2022 weights or real-image evaluation metrics are bundled.
- The included RandomForest artifact is trained only on synthetic data.
- SQLite is suitable for local use but not a substitute for a production concurrency/backup plan.
- Uploaded media is locally served; sensitive deployments need signed/authenticated media delivery and retention controls.
- The firmware has no persistent offline queue, secure element, OTA signing, or production certificate validation.
- Multiple-node spatial event de-duplication is not yet a learned/validated service.

## 22. Future Enhancements

- Train and evaluate Ultralytics weights on a documented RDD2022 split and publish generated model cards.
- Collect synchronized images, inertial data, speed, GNSS, and independent road labels over repeated traversals.
- Calibrate fusion and uncertainty; compare against vision-only and sensor-only baselines with grouped confidence intervals.
- Add segment-matching and event clustering for multiple nodes observing one defect.
- Incorporate measured traffic and weather under documented API/licensing terms.
- Add drift monitoring, model registry, approval, rollback, and shadow evaluation.
- Use MQTT with retained device identity and quality-of-service where operationally justified.
- Add persistent device buffering, watchdog, secure boot, signed OTA, certificate validation, and key rotation.
- Add PostgreSQL deployment tests, backups, observability, rate limiting, and authenticated object storage.
- Extend repair evidence with geometric area/box matching and human reviewer sign-off.

## 23. References

- Arya et al., [RDD2022: A Multi-national Image Dataset for Automatic Road Damage Detection](https://arxiv.org/abs/2209.08538).
- Ultralytics, [Model training](https://docs.ultralytics.com/modes/train).
- Ultralytics, [Object-detection datasets](https://docs.ultralytics.com/datasets/detect).
- Wokwi, [ESP32 simulation](https://docs.wokwi.com/guides/esp32).
- Wokwi, [ESP32 Wi-Fi](https://docs.wokwi.com/guides/esp32-wifi).
- Wokwi, [Supported hardware](https://docs.wokwi.com/getting-started/supported-hardware).
- Wokwi, [Diagram format](https://docs.wokwi.com/diagram-format).
- Wokwi, [Project configuration](https://docs.wokwi.com/vscode/project-config).
- Wokwi, [SSD1306 reference](https://docs.wokwi.com/parts/board-ssd1306).
- Wokwi, [HC-SR04 reference](https://docs.wokwi.com/parts/wokwi-hc-sr04).
- Espressif, [Arduino ESP32 documentation](https://docs.espressif.com/projects/arduino-esp32/en/latest/getting_started.html).
- FastAPI, [OAuth2 with JWT](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/).
- FastAPI, [Header parameters](https://fastapi.tiangolo.com/tutorial/header-params/).
- SQLAlchemy, [SQLAlchemy documentation](https://docs.sqlalchemy.org/).
- Alembic, [Alembic documentation](https://alembic.sqlalchemy.org/).
- OpenStreetMap contributors, [Copyright and license](https://www.openstreetmap.org/copyright).
- OWASP, [API Security Project](https://owasp.org/projects/api-security-project/).
- NIST, [SP 800-213 IoT Device Cybersecurity Guidance](https://doi.org/10.6028/NIST.SP.800-213).
- Bahga and Madisetti, [A Hands-On Approach textbook series](https://hands-on-books-series.com/).

Content based on web sources was rephrased for compliance with licensing restrictions. No citation or metric is fabricated.
