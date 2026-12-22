# Telemetry API Contract

This document describes the implemented FastAPI/Wokwi contract.

## Request

`POST /api/v1/telemetry`

Headers:

```http
Content-Type: application/json
X-API-Key: <device_uid>.<device_secret>
```

The device secret is returned once when an administrator registers a device. The database stores only its keyed hash. The backend derives `device_id` and `segment_id` from the authenticated device instead of trusting body identity fields.

Required body:

```json
{
  "idempotency_key": "NODE_001-a1b2c3d4-123456",
  "observed_at": "2026-11-28T12:00:00Z",
  "acceleration_x_g": 0.02,
  "acceleration_y_g": -0.01,
  "acceleration_z_g": 1.03,
  "gyro_x_dps": 1.2,
  "gyro_y_dps": 0.4,
  "gyro_z_dps": 0.1,
  "speed_kph": 35.0,
  "distance_cm": 100.0,
  "local_anomaly_score": 0.15,
  "simulated": true
}
```

The Wokwi sketch also sends `device_uid`, `road_segment_id`, static-location provenance, edge-analysis details, and device-health metadata. The current backend safely ignores those forward-compatible extra fields. Identity and segment assignment still come from the credential. The example values describe shape only and are not measured results.

## Validation

- `idempotency_key`: 8–128 characters and unique per authenticated device.
- `observed_at`: timezone-aware and within configured past/future windows.
- acceleration axes: -32 to 32 g.
- gyroscope axes: -4000 to 4000 degrees/second.
- speed: 0–300 km/h.
- optional distance: 0–100,000 cm.
- anomaly score: 0–1.
- `simulated`: retained so demonstration data remains distinguishable.

Missing or invalid credentials return 401. Invalid body or timestamp data returns 422. The application never writes a device key to activity logs.

## Idempotent responses

A new event returns HTTP 201:

```json
{
  "created": true,
  "telemetry": { "id": 123 }
}
```

A retry with the same device and `idempotency_key` returns HTTP 200 with `created: false` and the existing observation. The database unique constraint prevents a race from creating duplicates.

## Device heartbeat and offline state

`POST /api/v1/devices/heartbeat` uses the same `X-API-Key` and accepts an optional `firmware_version`. Successful telemetry also updates `last_seen_at` and state. Device listing marks stale online devices offline after `DEVICE_OFFLINE_SECONDS`.

## Storage

Telemetry stores authenticated device and road-segment foreign keys, raw XYZ inertial values, speed, distance, local anomaly score, UTC observation/receipt times, idempotency key, and simulation provenance. It indexes device, segment, observation time, and simulation state. Visual detections and repair evidence remain separate records.

## Firmware units

Adafruit MPU6050 events supply acceleration in m/s² and gyroscope values in rad/s. The firmware converts them to g and degrees/second before sending. The local edge score still uses calibrated magnitude/deviation values in the sensor library's native units.

FastAPI references: [header parameters](https://fastapi.tiangolo.com/tutorial/header-params/) and [SQL database tutorial](https://fastapi.tiangolo.com/tutorial/sql-databases/). Content based on web sources was rephrased for compliance with licensing restrictions.
