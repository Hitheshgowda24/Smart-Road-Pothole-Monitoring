"""Device and road-segment APIs."""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_current_device, get_current_user, require_roles
from ..models import Device, RoadSegment, User
from ..schemas import DeviceCreate, DeviceCreated, DeviceHeartbeat, DeviceOut, SegmentCreate, SegmentOut
from ..security import generate_device_credential, hash_device_secret
from ..services.audit import log_activity

segments = APIRouter(prefix="/segments", tags=["segments"])
devices = APIRouter(prefix="/devices", tags=["devices"])


@segments.get("", response_model=list[SegmentOut])
def list_segments(_: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return list(db.scalars(select(RoadSegment).order_by(RoadSegment.name)))


@segments.post("", response_model=SegmentOut, status_code=201)
def create_segment(payload: SegmentCreate, admin: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    if db.scalar(select(RoadSegment).where(RoadSegment.name == payload.name)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Segment name already exists")
    item = RoadSegment(**payload.model_dump())
    db.add(item)
    db.flush()
    log_activity(db, "segment.created", "road_segment", item.id, user_id=admin.id)
    db.commit(); db.refresh(item)
    return item


@segments.get("/{segment_id}", response_model=SegmentOut)
def get_segment(segment_id: int, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = db.get(RoadSegment, segment_id)
    if not item:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Segment not found")
    return item


@devices.get("", response_model=list[DeviceOut])
def list_devices(request: Request, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    now = datetime.now(UTC)
    result = list(db.scalars(select(Device).order_by(Device.device_uid)))
    changed = False
    for item in result:
        seen = item.last_seen_at
        if seen and seen.tzinfo is None:
            seen = seen.replace(tzinfo=UTC)
        if item.state == "online" and (not seen or (now - seen).total_seconds() > request.app.state.settings.device_offline_seconds):
            item.state = "offline"; changed = True
    if changed:
        db.commit()
    return result


@devices.post("", response_model=DeviceCreated, status_code=201)
def create_device(payload: DeviceCreate, request: Request, admin: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    if db.scalar(select(Device).where(Device.device_uid == payload.device_uid)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Device UID already exists")
    if payload.segment_id and not db.get(RoadSegment, payload.segment_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Segment not found")
    credential, secret = generate_device_credential(payload.device_uid)
    item = Device(**payload.model_dump(), api_key_hash=hash_device_secret(secret, request.app.state.settings.api_key_pepper))
    db.add(item); db.flush()
    log_activity(db, "device.created", "device", item.id, user_id=admin.id)
    db.commit(); db.refresh(item)
    return DeviceCreated(**DeviceOut.model_validate(item).model_dump(), api_key=credential)


@devices.post("/heartbeat", response_model=DeviceOut)
def heartbeat(payload: DeviceHeartbeat, device: Device = Depends(get_current_device), db: Session = Depends(get_db)):
    device.last_seen_at = datetime.now(UTC); device.state = "online"
    if payload.firmware_version:
        device.firmware_version = payload.firmware_version
    log_activity(db, "device.heartbeat", "device", device.id, device_id=device.id)
    db.commit(); db.refresh(device)
    return device
