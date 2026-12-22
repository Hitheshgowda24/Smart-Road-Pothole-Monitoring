"""Secure image upload and truthful RDD inference API."""

from datetime import datetime
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ai_service.fusion import FusionInput, acceleration_magnitude_g, fuse_evidence, gyro_magnitude_dps
from ai_service.vision import InvalidRDDModelError, ModelUnavailableError, UltralyticsRDDAdapter

from ..database import get_db
from ..dependencies import get_current_user
from ..models import Alert, Detection, ImageAsset, RoadSegment, Telemetry, User
from ..schemas import DetectionOut, ImageResult
from ..services.audit import log_activity
from ..services.uploads import store_image

router = APIRouter(prefix="/detections", tags=["detections"])


@router.get("", response_model=list[DetectionOut])
def list_detections(
    _: User = Depends(get_current_user), db: Session = Depends(get_db),
    segment_id: int | None = None, start: datetime | None = None,
    end: datetime | None = None, limit: int = 100,
):
    statement = select(Detection)
    if segment_id is not None: statement = statement.where(Detection.segment_id == segment_id)
    if start is not None: statement = statement.where(Detection.created_at >= start)
    if end is not None: statement = statement.where(Detection.created_at <= end)
    return list(db.scalars(statement.order_by(Detection.created_at.desc()).limit(min(max(limit, 1), 500))))


@router.post("/upload", response_model=ImageResult)
async def upload_and_detect(
    request: Request, image: UploadFile = File(...), segment_id: int | None = Form(default=None),
    user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    if segment_id is not None and not db.get(RoadSegment, segment_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Segment not found")
    settings = request.app.state.settings
    original, digest, size = await store_image(image, settings.upload_dir / "original", settings.max_upload_bytes)
    asset = ImageAsset(uploader_id=user.id, segment_id=segment_id, original_path=str(original), media_type=image.content_type, sha256=digest, size_bytes=size, status="pending")
    db.add(asset); db.flush()
    adapter = request.app.state.vision_adapter
    annotated = settings.upload_dir / "annotated" / original.name
    try:
        result = adapter.predict(original, annotated)
    except ModelUnavailableError as exc:
        asset.status = "model_unavailable"
        asset.model_metadata = {"reason": str(exc)}
        log_activity(db, "detection.model_unavailable", "image_asset", asset.id, user_id=user.id)
        db.commit(); db.refresh(asset)
        return ImageResult(image_id=asset.id, status=asset.status, original_url=f"/media/original/{original.name}", annotated_url=None, model_metadata=asset.model_metadata, detections=[])
    except InvalidRDDModelError as exc:
        asset.status = "failed"; asset.model_metadata = {"reason": str(exc)}
        db.commit()
        raise HTTPException(422, str(exc))

    latest = None
    repeats = 0
    if segment_id is not None:
        latest = db.scalar(select(Telemetry).where(Telemetry.segment_id == segment_id).order_by(Telemetry.observed_at.desc()).limit(1))
        repeats = db.scalar(select(func.count(Detection.id)).where(Detection.segment_id == segment_id)) or 0
    persisted = []
    for prediction in result.detections:
        fusion_input = FusionInput(visual_confidence=prediction.confidence, repeated_observations=repeats + 1)
        if latest:
            fusion_input = FusionInput(
                visual_confidence=prediction.confidence,
                acceleration_g=acceleration_magnitude_g(latest.acceleration_x_g, latest.acceleration_y_g, latest.acceleration_z_g),
                gyro_dps=gyro_magnitude_dps(latest.gyro_x_dps, latest.gyro_y_dps, latest.gyro_z_dps),
                speed_kph=latest.speed_kph, repeated_observations=repeats + 1,
            )
        fused = fuse_evidence(fusion_input)
        item = Detection(image_id=asset.id, segment_id=segment_id, class_code=prediction.class_code, confidence=prediction.confidence, x1=prediction.x1, y1=prediction.y1, x2=prediction.x2, y2=prediction.y2, vision_score=fused.vision_score, sensor_score=fused.sensor_score, fused_score=fused.fused_score, severity=fused.severity.value if fused.severity else None, explanation=fused.explanation, is_real_model_output=True)
        db.add(item); persisted.append(item)
        if fused.severity and fused.severity.value in {"high", "critical"}:
            db.add(Alert(segment_id=segment_id, alert_type="road_damage", severity=fused.severity.value, message=f"{prediction.class_code} detected with fused score {fused.fused_score:.3f}"))
    asset.status = "processed"; asset.annotated_path = result.annotated_path; asset.model_metadata = result.metadata
    log_activity(db, "detection.processed", "image_asset", asset.id, user_id=user.id, details={"count": len(persisted)})
    db.commit()
    for item in persisted: db.refresh(item)
    return ImageResult(image_id=asset.id, status=asset.status, original_url=f"/media/original/{original.name}", annotated_url=f"/media/annotated/{Path(result.annotated_path).name}", model_metadata=asset.model_metadata, detections=[DetectionOut.model_validate(item) for item in persisted])
