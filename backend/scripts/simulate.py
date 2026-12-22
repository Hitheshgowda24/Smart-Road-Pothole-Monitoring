"""Send deterministic, clearly labelled demo telemetry through the real HTTP API."""

import argparse
from datetime import UTC, datetime
import math
import time
from uuid import uuid4


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--api-key", required=True)
    parser.add_argument("--count", type=int, default=20)
    parser.add_argument("--interval", type=float, default=0.2)
    args = parser.parse_args()
    try:
        import httpx
    except ImportError as exc:
        parser.error(f"httpx is required: {exc}")
    for index in range(args.count):
        wave = abs(math.sin(index / 3))
        payload = {
            "idempotency_key": f"sim-{uuid4()}", "observed_at": datetime.now(UTC).isoformat(),
            "acceleration_x_g": round(0.1 * wave, 5), "acceleration_y_g": 0.02,
            "acceleration_z_g": round(1.0 + 0.8 * wave, 5),
            "gyro_x_dps": round(80 * wave, 5), "gyro_y_dps": 5, "gyro_z_dps": 2,
            "speed_kph": 30, "distance_cm": 100, "local_anomaly_score": round(0.7 * wave, 5),
            "simulated": True,
        }
        response = httpx.post(f"{args.url.rstrip('/')}/api/v1/telemetry", headers={"X-API-Key": args.api_key}, json=payload, timeout=10)
        response.raise_for_status()
        print(f"{index + 1}/{args.count}: telemetry_id={response.json()['telemetry']['id']}")
        time.sleep(max(0, args.interval))


if __name__ == "__main__":
    main()
