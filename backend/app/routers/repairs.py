"""Repair verification and before/after comparison API."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_current_user
from ..models import ImageAsset, MaintenanceRequest, RepairVerification, User
from ..schemas import RepairCreate, RepairOut
from ..services.audit import log_activity
from ..services.repairs import compare_images

router = APIRouter(prefix="/repairs", tags=["repairs"])


@router.get("", response_model=list[RepairOut])
def list_repairs(_: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return list(db.scalars(select(RepairVerification).order_by(RepairVerification.created_at.desc())))


@router.post("", response_model=RepairOut, status_code=201)
def verify_repair(payload: RepairCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    request_item = db.get(MaintenanceRequest, payload.maintenance_request_id)
    if not request_item: raise HTTPException(status.HTTP_404_NOT_FOUND, "Maintenance request not found")
    if payload.before_image_id == payload.after_image_id:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Before and after image IDs must be different")
    for image_id in (payload.before_image_id, payload.after_image_id):
        if not db.get(ImageAsset, image_id):
            raise HTTPException(status.HTTP_404_NOT_FOUND, f"Image {image_id} not found")
    comparison = compare_images(db, payload.before_image_id, payload.after_image_id)
    item = RepairVerification(
        **payload.model_dump(),
        verifier_id=user.id,
        status=comparison["status"],
        comparison=comparison,
    )
    db.add(item); db.flush()
    log_activity(db, "repair.verified", "repair_verification", item.id, user_id=user.id, details={"result": comparison["status"]})
    db.commit(); db.refresh(item)
    return item
