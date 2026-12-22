"""Run an in-process end-to-end smoke test against a fresh seeded database."""

from __future__ import annotations

import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.app.config import Settings
from backend.app.main import create_app


def main() -> None:
    with TemporaryDirectory(prefix="smart-road-smoke-") as directory:
        runtime = Path(directory)
        settings = Settings(
            database_url=f"sqlite:///{(runtime / 'smoke.db').as_posix()}",
            jwt_secret="smoke-test-jwt-secret-with-more-than-32-characters",
            api_key_pepper="smoke-test-device-pepper-with-more-than-32-characters",
            seed_development_data=True,
            upload_dir=runtime / "uploads",
            environment="test",
        )
        with TestClient(create_app(settings)) as client:
            health = client.get("/health")
            health.raise_for_status()
            token_response = client.post(
                "/api/v1/auth/token",
                data={"username": "admin", "password": "admin123!"},
            )
            token_response.raise_for_status()
            headers = {"Authorization": f"Bearer {token_response.json()['access_token']}"}

            devices = client.get("/api/v1/devices", headers=headers)
            segments = client.get("/api/v1/segments", headers=headers)
            telemetry = client.get("/api/v1/telemetry?limit=100", headers=headers)
            predictions = client.get("/api/v1/maintenance/predictions", headers=headers)
            analytics = client.get("/api/v1/analytics/summary", headers=headers)
            csv_report = client.get("/api/v1/reports/telemetry.csv", headers=headers)
            pdf_report = client.get("/api/v1/reports/summary.pdf", headers=headers)
            for response in (devices, segments, telemetry, predictions, analytics, csv_report, pdf_report):
                response.raise_for_status()

            assert {item["device_uid"] for item in devices.json()} == {"NODE_001", "NODE_002", "NODE_003"}
            assert len(segments.json()) == 3
            assert len(telemetry.json()) == 36
            assert all(item["simulated"] for item in telemetry.json())
            assert len(predictions.json()) == 3
            assert csv_report.content.removeprefix(b"\xef\xbb\xbf").startswith(b"id,")
            assert pdf_report.content.startswith(b"%PDF")

            prediction = predictions.json()[1]
            request_response = client.post(
                "/api/v1/maintenance/requests",
                headers=headers,
                json={
                    "segment_id": prediction["segment_id"],
                    "prediction_id": prediction["id"],
                    "title": "Smoke-test maintenance request",
                    "description": "Created by the automated integration smoke test.",
                    "priority": prediction["risk_level"] if prediction["risk_level"] in {"low", "moderate", "high", "critical"} else "moderate",
                },
            )
            request_response.raise_for_status()

            result = {
                "status": "passed",
                "health": health.json(),
                "devices": len(devices.json()),
                "segments": len(segments.json()),
                "simulated_telemetry": len(telemetry.json()),
                "maintenance_predictions": len(predictions.json()),
                "maintenance_request_id": request_response.json()["id"],
                "csv_bytes": len(csv_report.content),
                "pdf_bytes": len(pdf_report.content),
            }
            print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
