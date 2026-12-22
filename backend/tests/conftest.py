from pathlib import Path
import sys

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.app.config import Settings
from backend.app.main import create_app


@pytest.fixture
def app(tmp_path):
    settings = Settings(
        database_url=f"sqlite:///{(tmp_path / 'test.db').as_posix()}",
        jwt_secret="test-jwt-secret-with-more-than-32-characters",
        api_key_pepper="test-api-key-pepper-with-more-than-32-chars",
        seed_development_data=True,
        upload_dir=tmp_path / "uploads",
    )
    return create_app(settings)


@pytest.fixture
def client(app):
    with TestClient(app) as instance:
        yield instance


def login(client, username="admin", password="admin123!"):
    response = client.post("/api/v1/auth/token", data={"username": username, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def admin_headers(client):
    return login(client)


@pytest.fixture
def maintenance_headers(client):
    return login(client, "maintenance", "maint123!")


@pytest.fixture
def segment(client, admin_headers):
    response = client.post("/api/v1/segments", headers=admin_headers, json={
        "name": "Test Segment", "start_latitude": 12.0, "start_longitude": 77.0,
        "end_latitude": 12.01, "end_longitude": 77.01, "length_meters": 1500,
    })
    assert response.status_code == 201, response.text
    return response.json()


@pytest.fixture
def device(client, admin_headers, segment):
    response = client.post("/api/v1/devices", headers=admin_headers, json={"device_uid": "node_test", "name": "Test node", "segment_id": segment["id"]})
    assert response.status_code == 201, response.text
    return response.json()
