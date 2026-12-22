from datetime import UTC, datetime, timedelta

from sqlalchemy import inspect

from backend.app.models import Base


def test_health_and_required_tables(client, app):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["vision_model"] == "model_unavailable"
    tables = set(inspect(app.state.engine).get_table_names())
    assert {"users", "devices", "road_segments", "telemetry", "image_assets", "detections", "maintenance_predictions", "maintenance_requests", "repair_verifications", "alerts", "activity_logs"} <= tables


def test_auth_me_and_role_enforcement(client, admin_headers, maintenance_headers):
    assert client.get("/api/v1/auth/me", headers=admin_headers).json()["role"] == "admin"
    forbidden = client.post("/api/v1/segments", headers=maintenance_headers, json={"name": "No", "start_latitude": 0, "start_longitude": 0, "end_latitude": 1, "end_longitude": 1})
    assert forbidden.status_code == 403
    assert client.get("/api/v1/devices").status_code == 401


def test_device_key_is_returned_once_and_hash_not_exposed(client, admin_headers, device):
    assert device["api_key"].startswith("node_test.")
    listed = client.get("/api/v1/devices", headers=admin_headers).json()[0]
    assert "api_key" not in listed and "api_key_hash" not in listed


def _telemetry(key="event-0001", observed=None):
    return {
        "idempotency_key": key, "observed_at": (observed or datetime.now(UTC)).isoformat(),
        "acceleration_x_g": 0.1, "acceleration_y_g": 0.1, "acceleration_z_g": 1.4,
        "gyro_x_dps": 20, "gyro_y_dps": 10, "gyro_z_dps": 5,
        "speed_kph": 35, "distance_cm": 120, "local_anomaly_score": 0.8, "simulated": True,
    }


def test_telemetry_auth_idempotency_alert_and_heartbeat(client, admin_headers, device):
    headers = {"X-API-Key": device["api_key"]}
    first = client.post("/api/v1/telemetry", headers=headers, json=_telemetry())
    duplicate = client.post("/api/v1/telemetry", headers=headers, json=_telemetry())
    assert first.status_code == 201 and first.json()["created"] is True
    assert duplicate.status_code == 200 and duplicate.json()["created"] is False
    assert first.json()["telemetry"]["id"] == duplicate.json()["telemetry"]["id"]
    assert client.get("/api/v1/telemetry", headers=admin_headers).json()[0]["simulated"] is True
    alerts = client.get("/api/v1/alerts", headers=admin_headers).json()
    assert alerts[0]["alert_type"] == "sensor_anomaly"
    heartbeat = client.post("/api/v1/devices/heartbeat", headers=headers, json={"firmware_version": "1.2.3"})
    assert heartbeat.status_code == 200 and heartbeat.json()["state"] == "online"


def test_telemetry_rejects_bad_key_and_timestamp(client, device):
    assert client.post("/api/v1/telemetry", headers={"X-API-Key": "bad.key"}, json=_telemetry()).status_code == 401
    old = datetime.now(UTC) - timedelta(days=2)
    response = client.post("/api/v1/telemetry", headers={"X-API-Key": device["api_key"]}, json=_telemetry("event-old1", old))
    assert response.status_code == 422


def test_upload_controls_and_model_unavailable(client, admin_headers, segment):
    wrong = client.post("/api/v1/detections/upload", headers=admin_headers, data={"segment_id": segment["id"]}, files={"image": ("x.txt", b"text", "text/plain")})
    assert wrong.status_code == 415
    fake_png = b"\x89PNG\r\n\x1a\n" + b"minimal-test-content"
    response = client.post("/api/v1/detections/upload", headers=admin_headers, data={"segment_id": segment["id"]}, files={"image": ("road.png", fake_png, "image/png")})
    assert response.status_code == 200
    assert response.json()["status"] == "model_unavailable"
    assert response.json()["detections"] == []


def test_maintenance_workflow_uses_labelled_baseline(client, admin_headers, segment):
    prediction = client.post("/api/v1/maintenance/predict", headers=admin_headers, json={"segment_id": segment["id"], "mean_fused_score": 0.6, "max_fused_score": 0.8, "detection_count_30d": 10, "repeat_count": 4, "days_since_maintenance": 500, "simulated": True})
    assert prediction.status_code == 201
    assert prediction.json()["method"] == "rule_baseline" and prediction.json()["simulated"] is True
    work = client.post("/api/v1/maintenance/requests", headers=admin_headers, json={"segment_id": segment["id"], "prediction_id": prediction.json()["id"], "title": "Inspect", "description": "Inspect road damage", "priority": "high"})
    assert work.status_code == 201
    invalid = client.patch(f"/api/v1/maintenance/requests/{work.json()['id']}", headers=admin_headers, json={"status": "completed"})
    assert invalid.status_code == 409
    assert client.patch(f"/api/v1/maintenance/requests/{work.json()['id']}", headers=admin_headers, json={"status": "in_progress"}).status_code == 200
    assert client.patch(f"/api/v1/maintenance/requests/{work.json()['id']}", headers=admin_headers, json={"status": "completed"}).status_code == 200


def test_analytics_csv_pdf_and_activity(client, admin_headers, segment):
    summary = client.get("/api/v1/analytics/summary", headers=admin_headers)
    segment_count = len(client.get("/api/v1/segments", headers=admin_headers).json())
    assert summary.status_code == 200 and summary.json()["segments"] == segment_count
    assert client.get("/api/v1/analytics/activity", headers=admin_headers).status_code == 200
    csv_response = client.get("/api/v1/reports/telemetry.csv", headers=admin_headers)
    assert csv_response.status_code == 200 and csv_response.content.startswith(b"\xef\xbb\xbf")
    pdf = client.get("/api/v1/reports/summary.pdf", headers=admin_headers)
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF-1.4") and pdf.content.endswith(b"%%EOF\n")


def test_browser_cors_contract_and_report_headers(client, admin_headers):
    for origin in ("http://localhost:5173", "http://localhost:4173"):
        preflight = client.options(
            "/api/v1/analytics/summary",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "authorization",
            },
        )
        assert preflight.status_code == 200
        assert preflight.headers["access-control-allow-origin"] == origin

    report = client.get(
        "/api/v1/reports/telemetry.csv",
        headers={**admin_headers, "Origin": "http://localhost:5173"},
    )
    assert report.status_code == 200
    assert report.headers["content-disposition"] == "attachment; filename=telemetry.csv"
    assert "Content-Disposition" in report.headers["access-control-expose-headers"]


def test_browser_contract_routes_filters_and_acknowledgement(client, admin_headers, device, segment):
    telemetry_headers = {"X-API-Key": device["api_key"]}
    observed_at = datetime.now(UTC)
    created = client.post(
        "/api/v1/telemetry",
        headers=telemetry_headers,
        json=_telemetry("browser-event-0001", observed_at),
    )
    assert created.status_code == 201

    included = client.get(
        "/api/v1/telemetry",
        headers=admin_headers,
        params={"device_id": device["id"], "start": (observed_at - timedelta(seconds=1)).isoformat(), "end": (observed_at + timedelta(seconds=1)).isoformat()},
    )
    excluded = client.get(
        "/api/v1/telemetry",
        headers=admin_headers,
        params={"device_id": device["id"], "start": (observed_at + timedelta(minutes=1)).isoformat()},
    )
    assert len(included.json()) == 1
    assert excluded.json() == []

    open_alerts = client.get("/api/v1/alerts", headers=admin_headers, params={"status_filter": "open"})
    device_alerts = [item for item in open_alerts.json() if item["device_id"] == device["id"]]
    assert open_alerts.status_code == 200 and len(device_alerts) == 1
    alert_id = device_alerts[0]["id"]
    acknowledged = client.post(f"/api/v1/alerts/{alert_id}/acknowledge", headers=admin_headers)
    assert acknowledged.status_code == 200 and acknowledged.json()["status"] == "acknowledged"
    remaining = client.get("/api/v1/alerts", headers=admin_headers, params={"status_filter": "open"}).json()
    assert not [item for item in remaining if item["device_id"] == device["id"]]

    summary = client.get("/api/v1/analytics/summary", headers=admin_headers)
    assert summary.status_code == 200
    assert summary.json()["devices"]["total"] == len(client.get("/api/v1/devices", headers=admin_headers).json())
    assert sum(point["value"] for point in summary.json()["telemetry_trend"]) >= 1
    assert client.get("/api/v1/maintenance/predictions", headers=admin_headers).status_code == 200
    assert client.get("/api/v1/maintenance/requests", headers=admin_headers).status_code == 200


def test_report_download_contracts(client, admin_headers):
    csv_response = client.get("/api/v1/reports/telemetry.csv", headers=admin_headers)
    assert csv_response.status_code == 200
    assert csv_response.headers["content-type"].startswith("text/csv")
    assert csv_response.headers["content-disposition"] == "attachment; filename=telemetry.csv"
    pdf_response = client.get("/api/v1/reports/summary.pdf", headers=admin_headers)
    assert pdf_response.status_code == 200
    assert pdf_response.headers["content-type"] == "application/pdf"
    assert pdf_response.headers["content-disposition"] == "attachment; filename=smart-road-summary.pdf"


def _comparison_image(db, uploader_id, segment_id, score=None):
    from backend.app.models import Detection, ImageAsset

    image = ImageAsset(
        uploader_id=uploader_id,
        segment_id=segment_id,
        original_path=f"test-{score}.png",
        media_type="image/png",
        sha256=f"hash-{score}-{id(db)}",
        size_bytes=10,
        status="processed",
    )
    db.add(image)
    db.flush()
    if score is not None:
        db.add(Detection(
            image_id=image.id,
            segment_id=segment_id,
            class_code="D00",
            confidence=score,
            x1=0,
            y1=0,
            x2=1,
            y2=1,
            vision_score=score,
            sensor_score=None,
            fused_score=score,
            severity="high" if score >= .6 else "low",
            explanation="test evidence",
            is_real_model_output=True,
        ))
        db.flush()
    return image.id


def test_all_repair_comparison_categories(app, client, admin_headers, segment):
    from sqlalchemy import select

    from backend.app.models import User
    from backend.app.services.repairs import compare_images

    with app.state.session_factory() as db:
        user_id = db.scalar(select(User.id).where(User.username == "admin"))
        verified = (_comparison_image(db, user_id, segment["id"], .8), _comparison_image(db, user_id, segment["id"], .2))
        partial = (_comparison_image(db, user_id, segment["id"], .7), _comparison_image(db, user_id, segment["id"], .5))
        remains = (_comparison_image(db, user_id, segment["id"], .7), _comparison_image(db, user_id, segment["id"], .65))
        manual = (_comparison_image(db, user_id, segment["id"], .3), _comparison_image(db, user_id, segment["id"], .25))
        assert compare_images(db, *verified)["status"] == "repair_verified"
        assert compare_images(db, *partial)["status"] == "partially_improved"
        assert compare_images(db, *remains)["status"] == "damage_still_detected"
        assert compare_images(db, *manual)["status"] == "manual_inspection_required"
        db.commit()

    prediction = client.post("/api/v1/maintenance/predict", headers=admin_headers, json={"segment_id": segment["id"], "mean_fused_score": 0.6, "max_fused_score": 0.8, "detection_count_30d": 10, "repeat_count": 4, "days_since_maintenance": 500}).json()
    work = client.post("/api/v1/maintenance/requests", headers=admin_headers, json={"segment_id": segment["id"], "prediction_id": prediction["id"], "title": "Repair road", "description": "Complete and verify repair", "priority": "high"})
    assert work.status_code == 201
    response = client.post("/api/v1/repairs", headers=admin_headers, json={"maintenance_request_id": work.json()["id"], "before_image_id": verified[0], "after_image_id": verified[1], "notes": "Server comparison"})
    assert response.status_code == 201
    assert response.json()["status"] == "repair_verified"
    assert response.json()["comparison"]["status"] == "repair_verified"
