from fastapi.testclient import TestClient

from ai_service.api import create_ai_app


def test_ai_health_and_baselines():
    with TestClient(create_ai_app()) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["vision_model"] == "model_unavailable"
        fusion = client.post("/v1/fusion", json={"visual_confidence": 0.8, "acceleration_g": 1.9, "gyro_dps": 80, "speed_kph": 30, "repeated_observations": 3})
        assert fusion.status_code == 200
        assert fusion.json()["vision_score"] == 0.8
        assert fusion.json()["fused_score"] is not None
        prediction = client.post("/v1/maintenance/predict", json={"mean_fused_score": 0.5, "max_fused_score": 0.8, "detection_count_30d": 10, "repeat_count": 4, "days_since_maintenance": 300})
        assert prediction.status_code == 200
        assert prediction.json()["method"] == "rule_baseline"


def test_ai_service_key_and_unavailable_detection():
    with TestClient(create_ai_app(service_key="internal-test-key")) as client:
        payload = {"visual_confidence": 0.5}
        assert client.post("/v1/fusion", json=payload).status_code == 401
        assert client.post("/v1/fusion", json=payload, headers={"X-Service-Key": "wrong"}).status_code == 401
        assert client.post("/v1/fusion", json=payload, headers={"X-Service-Key": "internal-test-key"}).status_code == 200
        # Minimal signature-valid bytes reach the model boundary. No image decoder is
        # invoked because the adapter truthfully reports unavailable weights first.
        detection = client.post(
            "/v1/detect",
            files={"image": ("road.jpg", b"\xff\xd8\xff\x00", "image/jpeg")},
            headers={"X-Service-Key": "internal-test-key"},
        )
        assert detection.status_code == 200
        assert detection.json()["status"] == "model_unavailable"
        assert detection.json()["detections"] == []
