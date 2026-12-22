"""Explicit, idempotent development seed with labelled simulated data."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from ai_service.maintenance import MaintenanceFeatures, rule_baseline

from .models import Alert, Device, MaintenancePrediction, RoadSegment, Telemetry, User
from .security import hash_device_secret, hash_password


DEMO_DEVICE_KEYS = {
    "NODE_001": "NODE_001.demo-node-001-secret",
    "NODE_002": "NODE_002.demo-node-002-secret",
    "NODE_003": "NODE_003.demo-node-003-secret",
}


def seed_development(db: Session, api_key_pepper: str) -> None:
    """Create local demonstration records only when explicitly enabled.

    Every observation and prediction created here is marked simulated. The fixed
    device credentials are intentionally limited to this opt-in development seed.
    """
    accounts = [("admin", "admin123!", "admin"), ("maintenance", "maint123!", "maintenance")]
    users: dict[str, User] = {}
    for username, password, role in accounts:
        user = db.scalar(select(User).where(User.username == username))
        if user is None:
            user = User(username=username, password_hash=hash_password(password), role=role)
            db.add(user)
            db.flush()
        users[username] = user

    segment_specs = [
        ("SEG_001 - MG Road North", 12.9751, 77.6068, 12.9760, 77.6080, 180.0),
        ("SEG_002 - Residency Junction", 12.9719, 77.6062, 12.9728, 77.6074, 165.0),
        ("SEG_003 - Richmond Link", 12.9658, 77.5995, 12.9668, 77.6008, 190.0),
    ]
    segments: list[RoadSegment] = []
    for name, start_lat, start_lon, end_lat, end_lon, length in segment_specs:
        segment = db.scalar(select(RoadSegment).where(RoadSegment.name == name))
        if segment is None:
            segment = RoadSegment(
                name=name,
                start_latitude=start_lat,
                start_longitude=start_lon,
                end_latitude=end_lat,
                end_longitude=end_lon,
                length_meters=length,
                status="active",
            )
            db.add(segment)
            db.flush()
        segments.append(segment)

    node_specs = [
        ("NODE_001", "Normal Road Monitor", 0.08, 32.0, "online"),
        ("NODE_002", "Pothole Risk Monitor", 0.88, 24.0, "online"),
        ("NODE_003", "Crack Risk Monitor", 0.56, 38.0, "online"),
    ]
    devices: list[Device] = []
    now = datetime.now(UTC)
    for index, (uid, name, _score, _speed, state) in enumerate(node_specs):
        device = db.scalar(select(Device).where(Device.device_uid == uid))
        if device is None:
            secret = DEMO_DEVICE_KEYS[uid].split(".", 1)[1]
            device = Device(
                device_uid=uid,
                name=name,
                segment_id=segments[index].id,
                api_key_hash=hash_device_secret(secret, api_key_pepper),
                is_active=True,
                state=state,
                last_seen_at=now,
                firmware_version="wokwi-1.0.0",
            )
            db.add(device)
            db.flush()
        devices.append(device)

    # A short historical series supports charts without fabricating model detections.
    for node_index, (device, (_uid, _name, base_score, speed, _state)) in enumerate(zip(devices, node_specs)):
        existing = db.scalar(select(Telemetry.id).where(Telemetry.device_id == device.id).limit(1))
        if existing is None:
            for point in range(12):
                observed = now - timedelta(hours=(11 - point) * 6)
                variation = ((point % 4) - 1.5) * 0.02
                score = min(1.0, max(0.0, base_score + variation))
                db.add(Telemetry(
                    device_id=device.id,
                    segment_id=device.segment_id,
                    idempotency_key=f"development-seed-{device.device_uid}-{point}",
                    observed_at=observed,
                    received_at=observed + timedelta(seconds=1),
                    acceleration_x_g=round(score * 0.7, 4),
                    acceleration_y_g=round(0.02 + node_index * 0.01, 4),
                    acceleration_z_g=round(1.0 + score * 0.8, 4),
                    gyro_x_dps=round(score * 120, 3),
                    gyro_y_dps=round(score * 25, 3),
                    gyro_z_dps=round(score * 12, 3),
                    speed_kph=speed,
                    distance_cm=100.0 - node_index * 15,
                    local_anomaly_score=round(score, 4),
                    simulated=True,
                ))

    if db.scalar(select(Alert.id).where(Alert.message.like("%development simulation%"))) is None:
        db.add_all([
            Alert(
                segment_id=segments[1].id,
                device_id=devices[1].id,
                alert_type="road_anomaly",
                severity="critical",
                status="open",
                message="High vibration and pothole condition from development simulation",
            ),
            Alert(
                segment_id=segments[2].id,
                device_id=devices[2].id,
                alert_type="road_anomaly",
                severity="moderate",
                status="open",
                message="Moderate vibration and crack condition from development simulation",
            ),
        ])

    for index, (segment, (_uid, _name, score, _speed, _state)) in enumerate(zip(segments, node_specs)):
        if db.scalar(select(MaintenancePrediction.id).where(MaintenancePrediction.segment_id == segment.id)) is None:
            features = MaintenanceFeatures(
                mean_fused_score=score * 0.8,
                max_fused_score=score,
                detection_count_30d=index * 4,
                repeat_count=index * 3,
                days_since_maintenance=120 + index * 220,
            )
            decision = rule_baseline(features)
            db.add(MaintenancePrediction(
                segment_id=segment.id,
                method=decision.method,
                risk_score=decision.risk_score,
                risk_level=decision.risk_level,
                recommended_action=decision.recommended_action,
                model_version=decision.model_version,
                input_features={
                    "mean_fused_score": features.mean_fused_score,
                    "max_fused_score": features.max_fused_score,
                    "detection_count_30d": features.detection_count_30d,
                    "repeat_count": features.repeat_count,
                    "days_since_maintenance": features.days_since_maintenance,
                    "provenance": "simulated_development_seed",
                },
                simulated=True,
            ))

    db.commit()
