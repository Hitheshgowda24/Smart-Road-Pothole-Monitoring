"""Maintenance prediction and work-request APIs."""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ai_service.maintenance import MaintenanceFeatures

from ..database import get_db
from ..dependencies import get_current_user
from ..models import MaintenancePrediction, MaintenanceRequest, RoadSegment, User
from ..schemas import MaintenanceRequestCreate, MaintenanceRequestOut, MaintenanceStatusUpdate, PredictionInput, PredictionOut
from ..services.audit import log_activity

router = APIRouter(prefix="/maintenance", tags=["maintenance"])


@router.post("/predict", response_model=PredictionOut, status_code=201)
def predict(payload: PredictionInput, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not db.get(RoadSegment, payload.segment_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Segment not found")
    fields = payload.model_dump(exclude={"segment_id", "simulated"})
    decision = request.app.state.maintenance_predictor.predict(MaintenanceFeatures(**fields))
    item = MaintenancePrediction(segment_id=payload.segment_id, method=decision.method, risk_score=decision.risk_score, risk_level=decision.risk_level, recommended_action=decision.recommended_action, model_version=decision.model_version, input_features=fields, simulated=payload.simulated)
    db.add(item); db.flush()
    log_activity(db, "maintenance.predicted", "maintenance_prediction", item.id, user_id=user.id, details={"method": decision.method})
    db.commit(); db.refresh(item)
    return item


@router.get("/predictions", response_model=list[PredictionOut])
def predictions(_: User = Depends(get_current_user), db: Session = Depends(get_db), limit: int = 100):
    return list(db.scalars(select(MaintenancePrediction).order_by(MaintenancePrediction.created_at.desc()).limit(min(max(limit, 1), 500))))


@router.post("/requests", response_model=MaintenanceRequestOut, status_code=201)
def create_request(payload: MaintenanceRequestCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not db.get(RoadSegment, payload.segment_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Segment not found")
    if payload.prediction_id:
        prediction = db.get(MaintenancePrediction, payload.prediction_id)
        if not prediction:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Prediction not found")
        if prediction.segment_id != payload.segment_id:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Prediction and maintenance request must use the same segment")
    item = MaintenanceRequest(**payload.model_dump(), created_by_id=user.id)
    db.add(item); db.flush()
    log_activity(db, "maintenance_request.created", "maintenance_request", item.id, user_id=user.id)
    db.commit(); db.refresh(item)
    return item


@router.get("/requests", response_model=list[MaintenanceRequestOut])
def requests(_: User = Depends(get_current_user), db: Session = Depends(get_db), status_filter: str | None = None):
    statement = select(MaintenanceRequest)
    if status_filter: statement = statement.where(MaintenanceRequest.status == status_filter)
    return list(db.scalars(statement.order_by(MaintenanceRequest.created_at.desc())))


@router.patch("/requests/{request_id}", response_model=MaintenanceRequestOut)
def update_request(request_id: int, payload: MaintenanceStatusUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = db.get(MaintenanceRequest, request_id)
    if not item: raise HTTPException(status.HTTP_404_NOT_FOUND, "Maintenance request not found")
    transitions = {"open": {"assigned", "in_progress", "cancelled"}, "assigned": {"in_progress", "cancelled"}, "in_progress": {"completed", "cancelled"}, "completed": set(), "cancelled": set()}
    if payload.status != item.status and payload.status not in transitions.get(item.status, set()):
        raise HTTPException(status.HTTP_409_CONFLICT, f"Cannot transition from {item.status} to {payload.status}")
    item.status = payload.status
    if payload.status == "completed": item.completed_at = datetime.now(UTC)
    log_activity(db, "maintenance_request.updated", "maintenance_request", item.id, user_id=user.id, details={"status": item.status})
    db.commit(); db.refresh(item)
    return item
