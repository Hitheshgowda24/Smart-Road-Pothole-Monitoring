"""Validate repository structure, JSON, Wokwi profiles, and documentation claims."""

from __future__ import annotations

import json
from pathlib import Path
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = [
    "README.md", ".env.example", "docker-compose.yml", "requirements.txt",
    "backend/app/main.py", "backend/alembic.ini", "backend/migrations/env.py",
    "ai_service/api.py", "ai_service/vision.py", "ai_service/fusion.py", "ai_service/maintenance.py",
    "frontend/package.json", "frontend/src/App.tsx",
    "wokwi/diagram.json", "wokwi/wokwi.toml", "wokwi/sketch.ino", "wokwi/libraries.txt",
    "docs/DISSERTATION.md", "docs/architecture/DIAGRAMS.md",
]


def fail(message: str) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(1)


def main() -> None:
    missing = [path for path in REQUIRED if not (ROOT / path).is_file()]
    if missing:
        fail("missing required files: " + ", ".join(missing))

    diagram = json.loads((ROOT / "wokwi/diagram.json").read_text(encoding="utf-8"))
    part_types = {part["type"] for part in diagram["parts"]}
    expected_parts = {"board-esp32-devkit-v1", "wokwi-mpu6050", "board-ssd1306", "wokwi-hc-sr04", "wokwi-buzzer"}
    if not expected_parts.issubset(part_types):
        fail(f"Wokwi parts missing: {sorted(expected_parts - part_types)}")
    tomllib.loads((ROOT / "wokwi/wokwi.toml").read_text(encoding="utf-8"))
    sketch = (ROOT / "wokwi/sketch.ino").read_text(encoding="utf-8")
    firmware_tokens = [
        'doc["idempotency_key"]', 'doc["observed_at"]',
        'doc["acceleration_x_g"]', 'doc["gyro_x_dps"]',
        'doc["speed_kph"]', 'doc["local_anomaly_score"]',
        'doc["simulated"]', 'http.addHeader("X-API-Key"',
    ]
    absent = [token for token in firmware_tokens if token not in sketch]
    if absent:
        fail("firmware/backend contract tokens missing: " + ", ".join(absent))

    profile_ids = set()
    for number in (1, 2, 3):
        profile = json.loads((ROOT / f"firmware/node_{number:03d}/profile.json").read_text(encoding="utf-8"))
        profile_ids.add(profile["node_id"])
        if not profile.get("simulation"):
            fail(f"NODE_{number:03d} profile must state simulated=true")
    if profile_ids != {"NODE_001", "NODE_002", "NODE_003"}:
        fail(f"unexpected node profiles: {sorted(profile_ids)}")

    dissertation = (ROOT / "docs/DISSERTATION.md").read_text(encoding="utf-8")
    if sum(1 for line in dissertation.splitlines() if line.startswith("## ")) < 23:
        fail("dissertation contains fewer than 23 top-level sections")

    print(json.dumps({
        "status": "passed",
        "required_files": len(REQUIRED),
        "wokwi_parts": len(diagram["parts"]),
        "wokwi_connections": len(diagram["connections"]),
        "node_profiles": sorted(profile_ids),
    }, indent=2))


if __name__ == "__main__":
    main()
