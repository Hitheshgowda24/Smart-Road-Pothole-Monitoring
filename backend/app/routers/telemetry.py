"""Authenticated telemetry ingestion and history."""

from datetime import datetime

from fastapi import APIRouter, Depends, Query, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_current_device, get_current_user
from ..models import Device, Telemetry, User
from ..schemas import TelemetryCreate, TelemetryIngestResponse, TelemetryOut
from ..services.telemetry import ingest

router = APIRouter(prefix="/telemetry", tags=["telemetry"])


@router.post("", response_model=TelemetryIngestResponse)
def create_telemetry(payload: TelemetryCreate, request: Request, response: Response, device: Device = Depends(get_current_device), db: Session = Depends(get_db)):
    item, created = ingest(db, device, payload, past_hours=request.app.state.settings.telemetry_past_hours, future_minutes=request.app.state.settings.telemetry_future_minutes)
    response.status_code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
    return TelemetryIngestResponse(created=created, telemetry=TelemetryOut.model_validate(item))


@router.get("", response_model=list[TelemetryOut])
def history(
    _: User = Depends(get_current_user), db: Session = Depends(get_db),
    device_id: int | None = None, segment_id: int | None = None,
    start: datetime | None = None, end: datetime | None = None,
    limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0),
):
    statement = select(Telemetry)
    if device_id is not None: statement = statement.where(Telemetry.device_id == device_id)
    if segment_id is not None: statement = statement.where(Telemetry.segment_id == segment_id)
    if start is not None: statement = statement.where(Telemetry.observed_at >= start)
    if end is not None: statement = statement.where(Telemetry.observed_at <= end)
    return list(db.scalars(statement.order_by(Telemetry.observed_at.desc()).offset(offset).limit(limit)))
