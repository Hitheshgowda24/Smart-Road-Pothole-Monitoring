# Test Plan and Results Register

## Evidence policy

An expected outcome is not an observed result. This register separates automated software evidence, Wokwi simulation checks, dataset evaluation, and field validation. Simulated and synthetic records never count as real-road evidence.

## Requested end-to-end scenarios

| ID | Scenario | Implemented test path | Current evidence |
|---|---|---|---|
| S01 | Normal road | Fusion tests and seeded `NODE_001` low anomaly | Automated deterministic software test passed; field validation not run |
| S02 | Small pothole | Sensor-fusion boundary fixture plus D40-capable vision contract | Software path passed; requires RDD weights/image set for visual metric |
| S03 | Large pothole | High sensor score + high D40 vision evidence | Software path passed; field validation not run |
| S04 | Longitudinal crack | D00 class validation in vision adapter | Mocked compatible-output contract passed; no RDD weights configured |
| S05 | Transverse crack | D10 class validation in vision adapter | Mocked compatible-output contract passed; no RDD weights configured |
| S06 | Alligator crack | D20 class validation in vision adapter | Mocked compatible-output contract passed; no RDD weights configured |
| S07 | High vibration without visual damage | Sensor-only and missing-vision fusion fixture | Automated test passed; fused explanation preserves modality state |
| S08 | Visual damage with low vibration | Vision-only and low-sensor fusion fixture | Automated test passed; field reliability not established |
| S09 | Multiple nodes reporting one issue | Multi-device/segment API and idempotency services | Multi-node API paths passed; spatial de-duplication remains future research |
| S10 | Device offline and reconnecting | Firmware backoff/state logic and backend stale-device logic | Backend automated path passed; Wokwi network interruption remains manual |
| S11 | Repair verification | Four server comparison branches | Automated tests passed for verified, partial, still detected, and manual inspection |

## Executed automated evidence

Validation on 28 November 2026 used Windows, Python 3.15.2, Node.js 24.11.1, and npm 11.6.2.

| Check | Observed result |
|---|---|
| Backend and AI pytest with scikit-learn installed | 27 passed; one Starlette dependency deprecation warning |
| Fresh seeded in-process smoke test | 3 devices, 3 segments, 36 simulated telemetry records, 3 predictions, maintenance request, CSV and PDF all verified |
| Python compilation | `backend`, `ai_service`, and `scripts` compiled |
| Alembic initial migration | Applied to fresh SQLite DB; 11 domain tables plus `alembic_version` inspected |
| Project/Wokwi static validator | 18 required files, 15 Wokwi parts, 31 connections, and 3 unique node profiles passed |
| Firmware compilation | Arduino CLI 1.6.0 + ESP32 core 3.3.5 passed; flash 1,118,263 bytes (85%), dynamic memory 49,632 bytes (15%) |
| Frontend TypeScript check | Passed |
| Frontend production build | Passed; 2,837 modules transformed by Vite |
| Frontend runtime dependency audit | 0 reported vulnerabilities at execution time |
| Maintenance training/persistence test | Train, persist, reload, and predict test passed |
| AI command interfaces | RDD conversion, validation, training/evaluation, and maintenance training/evaluation `--help` commands passed |

The test-client warning comes from the installed FastAPI/Starlette HTTP test-client compatibility layer, not a failing project assertion.

## Synthetic maintenance demonstration

A deterministic 500-row synthetic dataset was generated with seed 42 and provenance `synthetic_demo_only_not_real_validation`. The grouped holdout run produced its own model card and artifact. Those numeric metrics are retained in `models/maintenance-demo-synthetic.model-card.json` and are not repeated as road-performance claims. A second evaluation on the same complete synthetic source demonstrates artifact loading only; it is not an independent benchmark.

## Vision evaluation status

No compatible RDD2022 weights were trained or supplied in this environment. Therefore:

- mAP is not available;
- real-image D00/D10/D20/D40 precision, recall, F1, and confusion matrix are not available;
- the API correctly reports `model_unavailable` and persists no fake detections;
- unavailable-model and mocked-compatible-output adapter paths passed.

Run `ai_service.training.evaluate_rdd` on held-out RDD data to generate real mAP artifacts.

## Vision-only, sensor-only, and fused comparison protocol

Use one labelled event table where each event has image ground truth, synchronized telemetry, speed, segment, and traversal identity. Evaluate three decision columns against the same split:

1. vision confidence/class decision;
2. sensor anomaly decision;
3. fused decision.

Report precision, recall, F1, confusion matrix, class support, missing-modality counts, and confidence intervals. Group all observations from one road event/segment traversal into one split to prevent leakage. Only then can the study test whether fusion improves reliability.

## Wokwi manual checks

Wokwi CLI runtime requires a user-provided token and was unavailable during implementation. The following remain manual:

- start Wokwi and confirm MPU calibration, OLED, all LED/buzzer states, potentiometer bands, and button modes;
- confirm the JSON uses `idempotency_key`, `observed_at`, XYZ units, `simulated`, and `X-API-Key`;
- use a reachable authorized endpoint and verify 201 then idempotent 200 behavior;
- interrupt networking and observe capped backoff and `COMMS DEGRADED`;
- run all three profiles with distinct credentials.

Static parsing does not prove those runtime behaviors.

## Performance measurement template

| Run ID | Evidence type | Environment | Samples | Successes | Failures | Latency method | Result artifact |
|---|---|---|---:|---:|---:|---|---|
| Not run | Wokwi HTTP delivery | Not run | — | — | — | No network run | — |
| Not run | Field road validation | Not run | — | — | — | No field study | — |

API response time and telemetry delivery success rate must be measured under a named workload and retained as raw output before reporting a value.
