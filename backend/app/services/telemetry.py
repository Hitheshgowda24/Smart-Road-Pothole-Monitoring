"""Telemetry ingestion domain service."""

from datetime import UTC, datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..models import Alert, Device, Telemetry
from ..schemas import TelemetryCreate
from .audit import log_activity


def ingest(db: Session, device: Device, payload: TelemetryCreate, *, past_hours: int, future_minutes: int) -> tuple[Telemetry, bool]:
    observed = payload.observed_at.astimezone(UTC)
    now = datetime.now(UTC)
    if observed < now - timedelta(hours=past_hours) or observed > now + timedelta(minutes=future_minutes):
        raise HTTPException(422, "observed_at is outside the accepted timestamp window")
    existing = db.scalar(select(Telemetry).where(Telemetry.device_id == device.id, Telemetry.idempotency_key == payload.idempotency_key))
    if existing:
        return existing, False
    item = Telemetry(device_id=device.id, segment_id=device.segment_id, **payload.model_dump())
    device.last_seen_at = now
    device.state = "online"
    db.add(item)
    if payload.local_anomaly_score >= 0.75:
        db.add(Alert(segment_id=device.segment_id, device_id=device.id, alert_type="sensor_anomaly", severity="critical" if payload.local_anomaly_score >= 0.9 else "high", message=f"Device {device.device_uid} reported anomaly score {payload.local_anomaly_score:.3f}"))
    log_activity(db, "telemetry.ingested", "telemetry", device_id=device.id, details={"idempotency_key": payload.idempotency_key, "simulated": payload.simulated})
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = db.scalar(select(Telemetry).where(Telemetry.device_id == device.id, Telemetry.idempotency_key == payload.idempotency_key))
        if existing:
            return existing, False
        raise
    db.refresh(item)
    return item, True
