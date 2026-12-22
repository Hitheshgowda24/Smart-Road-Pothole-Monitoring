"""Alerts, analytics, activity, and generated reports."""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_current_user
from ..models import ActivityLog, Alert, Detection, Device, MaintenanceRequest, RoadSegment, Telemetry, User
from ..schemas import ActivityOut, AlertOut
from ..services.audit import log_activity
from ..services.reports import csv_bytes, simple_pdf

alerts = APIRouter(prefix="/alerts", tags=["alerts"])
analytics = APIRouter(prefix="/analytics", tags=["analytics"])
reports = APIRouter(prefix="/reports", tags=["reports"])


@alerts.get("", response_model=list[AlertOut])
def list_alerts(_: User = Depends(get_current_user), db: Session = Depends(get_db), status_filter: str | None = None):
    statement = select(Alert)
    if status_filter: statement = statement.where(Alert.status == status_filter)
    return list(db.scalars(statement.order_by(Alert.created_at.desc())))


@alerts.post("/{alert_id}/acknowledge", response_model=AlertOut)
def acknowledge(alert_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = db.get(Alert, alert_id)
    if not item: raise HTTPException(status.HTTP_404_NOT_FOUND, "Alert not found")
    item.status = "acknowledged"; item.acknowledged_by_id = user.id; item.acknowledged_at = datetime.now(UTC)
    log_activity(db, "alert.acknowledged", "alert", item.id, user_id=user.id)
    db.commit(); db.refresh(item)
    return item


@analytics.get("/summary")
def summary(
    _: User = Depends(get_current_user), db: Session = Depends(get_db),
    segment_id: int | None = None, start: datetime | None = None, end: datetime | None = None,
):
    telemetry_filters = []
    detection_filters = []
    alert_filters = []
    if segment_id is not None:
        telemetry_filters.append(Telemetry.segment_id == segment_id)
        detection_filters.append(Detection.segment_id == segment_id)
        alert_filters.append(Alert.segment_id == segment_id)
    if start is not None:
        telemetry_filters.append(Telemetry.observed_at >= start)
        detection_filters.append(Detection.created_at >= start)
        alert_filters.append(Alert.created_at >= start)
    if end is not None:
        telemetry_filters.append(Telemetry.observed_at <= end)
        detection_filters.append(Detection.created_at <= end)
        alert_filters.append(Alert.created_at <= end)

    telemetry_count = select(func.count(Telemetry.id)).where(*telemetry_filters)
    detection_count = select(func.count(Detection.id)).where(*detection_filters)
    severity_rows = db.execute(
        select(Detection.severity, func.count()).where(*detection_filters).group_by(Detection.severity)
    ).all()
    class_rows = db.execute(
        select(Detection.class_code, func.count()).where(*detection_filters).group_by(Detection.class_code)
    ).all()
    telemetry_trend_rows = db.execute(
        select(func.date(Telemetry.observed_at), func.count(Telemetry.id))
        .where(*telemetry_filters)
        .group_by(func.date(Telemetry.observed_at))
        .order_by(func.date(Telemetry.observed_at))
    ).all()
    condition_trend_rows = db.execute(
        select(func.date(Detection.created_at), func.avg(Detection.fused_score))
        .where(Detection.fused_score.is_not(None), *detection_filters)
        .group_by(func.date(Detection.created_at))
        .order_by(func.date(Detection.created_at))
    ).all()
    average_damage = db.scalar(
        select(func.avg(Detection.fused_score)).where(Detection.fused_score.is_not(None), *detection_filters)
    )
    open_alerts = select(func.count(Alert.id)).where(Alert.status == "open", *alert_filters)
    simulated_telemetry = select(func.count(Telemetry.id)).where(Telemetry.simulated.is_(True), *telemetry_filters)

    return {
        "devices": {
            "total": db.scalar(select(func.count(Device.id))) or 0,
            "online": db.scalar(select(func.count(Device.id)).where(Device.state == "online")) or 0,
        },
        "segments": db.scalar(select(func.count(RoadSegment.id))) or 0,
        "telemetry_observations": db.scalar(telemetry_count) or 0,
        "detections": db.scalar(detection_count) or 0,
        "average_condition": None if average_damage is None else round(1.0 - float(average_damage), 6),
        "detection_severity": {key or "unclassified": count for key, count in severity_rows},
        "detection_classes": {key: count for key, count in class_rows},
        "open_alerts": db.scalar(open_alerts) or 0,
        "open_maintenance_requests": db.scalar(select(func.count(MaintenanceRequest.id)).where(MaintenanceRequest.status.in_(["open", "assigned", "in_progress"]))) or 0,
        "simulated_telemetry": db.scalar(simulated_telemetry) or 0,
        "telemetry_trend": [{"timestamp": day, "value": count} for day, count in telemetry_trend_rows],
        "condition_trend": [
            {"timestamp": day, "value": round(1.0 - float(score), 6)}
            for day, score in condition_trend_rows
        ],
    }


@analytics.get("/segments")
def segment_analytics(_: User = Depends(get_current_user), db: Session = Depends(get_db)):
    segments = list(db.scalars(select(RoadSegment).order_by(RoadSegment.name)))
    result = []
    for segment in segments:
        result.append({
            "segment_id": segment.id, "name": segment.name,
            "telemetry_count": db.scalar(select(func.count(Telemetry.id)).where(Telemetry.segment_id == segment.id)) or 0,
            "detection_count": db.scalar(select(func.count(Detection.id)).where(Detection.segment_id == segment.id)) or 0,
            "max_fused_score": db.scalar(select(func.max(Detection.fused_score)).where(Detection.segment_id == segment.id)),
            "latitude": segment.start_latitude, "longitude": segment.start_longitude,
        })
    return result


@analytics.get("/activity", response_model=list[ActivityOut])
def activity(_: User = Depends(get_current_user), db: Session = Depends(get_db), limit: int = 100):
    return list(db.scalars(select(ActivityLog).order_by(ActivityLog.created_at.desc()).limit(min(max(limit, 1), 500))))


@reports.get("/telemetry.csv")
def telemetry_csv(_: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items = list(db.scalars(select(Telemetry).order_by(Telemetry.observed_at.desc()).limit(10000)))
    data = csv_bytes(
        ["id", "device_id", "segment_id", "observed_at", "speed_kph", "local_anomaly_score", "simulated"],
        [[x.id, x.device_id, x.segment_id, x.observed_at.isoformat(), x.speed_kph, x.local_anomaly_score, x.simulated] for x in items],
    )
    return Response(data, media_type="text/csv", headers={"Content-Disposition": "attachment; filename=telemetry.csv"})


@reports.get("/summary.pdf")
def summary_pdf(_: User = Depends(get_current_user), db: Session = Depends(get_db)):
    lines = [
        f"Generated at: {datetime.now(UTC).isoformat()}",
        f"Road segments: {db.scalar(select(func.count(RoadSegment.id))) or 0}",
        f"Devices: {db.scalar(select(func.count(Device.id))) or 0}",
        f"Telemetry observations: {db.scalar(select(func.count(Telemetry.id))) or 0}",
        f"Detections from real model output: {db.scalar(select(func.count(Detection.id)).where(Detection.is_real_model_output.is_(True))) or 0}",
        f"Open alerts: {db.scalar(select(func.count(Alert.id)).where(Alert.status == 'open')) or 0}",
        "Metrics summarize current database records; no model-quality claims are inferred.",
    ]
    return Response(simple_pdf("Smart Road Monitoring Summary", lines), media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=smart-road-summary.pdf"})
