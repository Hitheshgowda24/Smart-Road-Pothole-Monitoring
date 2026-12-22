"""Normalized SQLAlchemy models for the smart-road domain."""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def now_utc() -> datetime:
    return datetime.now(UTC)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)


class User(TimestampMixin, Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(24), index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class RoadSegment(TimestampMixin, Base):
    __tablename__ = "road_segments"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160), unique=True)
    start_latitude: Mapped[float] = mapped_column(Float)
    start_longitude: Mapped[float] = mapped_column(Float)
    end_latitude: Mapped[float] = mapped_column(Float)
    end_longitude: Mapped[float] = mapped_column(Float)
    length_meters: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String(24), default="active", index=True)
    devices: Mapped[list["Device"]] = relationship(back_populates="segment")


class Device(TimestampMixin, Base):
    __tablename__ = "devices"
    id: Mapped[int] = mapped_column(primary_key=True)
    device_uid: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120))
    segment_id: Mapped[int | None] = mapped_column(ForeignKey("road_segments.id"), nullable=True, index=True)
    api_key_hash: Mapped[str] = mapped_column(String(64))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    state: Mapped[str] = mapped_column(String(24), default="offline", index=True)
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    firmware_version: Mapped[str | None] = mapped_column(String(80), nullable=True)
    segment: Mapped[RoadSegment | None] = relationship(back_populates="devices")
    telemetry: Mapped[list["Telemetry"]] = relationship(back_populates="device")


class Telemetry(Base):
    __tablename__ = "telemetry"
    __table_args__ = (
        UniqueConstraint("device_id", "idempotency_key", name="uq_telemetry_device_idempotency"),
        Index("ix_telemetry_segment_observed", "segment_id", "observed_at"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id"), index=True)
    segment_id: Mapped[int | None] = mapped_column(ForeignKey("road_segments.id"), nullable=True, index=True)
    idempotency_key: Mapped[str] = mapped_column(String(128))
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, index=True)
    acceleration_x_g: Mapped[float] = mapped_column(Float)
    acceleration_y_g: Mapped[float] = mapped_column(Float)
    acceleration_z_g: Mapped[float] = mapped_column(Float)
    gyro_x_dps: Mapped[float] = mapped_column(Float)
    gyro_y_dps: Mapped[float] = mapped_column(Float)
    gyro_z_dps: Mapped[float] = mapped_column(Float)
    speed_kph: Mapped[float] = mapped_column(Float)
    distance_cm: Mapped[float | None] = mapped_column(Float, nullable=True)
    local_anomaly_score: Mapped[float] = mapped_column(Float)
    simulated: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    device: Mapped[Device] = relationship(back_populates="telemetry")


class ImageAsset(TimestampMixin, Base):
    __tablename__ = "image_assets"
    id: Mapped[int] = mapped_column(primary_key=True)
    uploader_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    segment_id: Mapped[int | None] = mapped_column(ForeignKey("road_segments.id"), nullable=True, index=True)
    original_path: Mapped[str] = mapped_column(String(500))
    annotated_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    media_type: Mapped[str] = mapped_column(String(80))
    sha256: Mapped[str] = mapped_column(String(64), index=True)
    size_bytes: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(32), index=True)
    model_metadata: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    detections: Mapped[list["Detection"]] = relationship(back_populates="image", cascade="all, delete-orphan")


class Detection(TimestampMixin, Base):
    __tablename__ = "detections"
    id: Mapped[int] = mapped_column(primary_key=True)
    image_id: Mapped[int] = mapped_column(ForeignKey("image_assets.id"), index=True)
    segment_id: Mapped[int | None] = mapped_column(ForeignKey("road_segments.id"), nullable=True, index=True)
    class_code: Mapped[str] = mapped_column(String(3), index=True)
    confidence: Mapped[float] = mapped_column(Float)
    x1: Mapped[float] = mapped_column(Float)
    y1: Mapped[float] = mapped_column(Float)
    x2: Mapped[float] = mapped_column(Float)
    y2: Mapped[float] = mapped_column(Float)
    vision_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    sensor_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    fused_score: Mapped[float | None] = mapped_column(Float, nullable=True, index=True)
    severity: Mapped[str | None] = mapped_column(String(24), nullable=True, index=True)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_real_model_output: Mapped[bool] = mapped_column(Boolean, default=True)
    image: Mapped[ImageAsset] = relationship(back_populates="detections")


class MaintenancePrediction(TimestampMixin, Base):
    __tablename__ = "maintenance_predictions"
    id: Mapped[int] = mapped_column(primary_key=True)
    segment_id: Mapped[int] = mapped_column(ForeignKey("road_segments.id"), index=True)
    method: Mapped[str] = mapped_column(String(40), index=True)
    risk_score: Mapped[float] = mapped_column(Float)
    risk_level: Mapped[str] = mapped_column(String(24), index=True)
    recommended_action: Mapped[str] = mapped_column(Text)
    model_version: Mapped[str | None] = mapped_column(String(80), nullable=True)
    input_features: Mapped[dict[str, Any]] = mapped_column(JSON)
    simulated: Mapped[bool] = mapped_column(Boolean, default=False)


class MaintenanceRequest(TimestampMixin, Base):
    __tablename__ = "maintenance_requests"
    id: Mapped[int] = mapped_column(primary_key=True)
    segment_id: Mapped[int] = mapped_column(ForeignKey("road_segments.id"), index=True)
    prediction_id: Mapped[int | None] = mapped_column(ForeignKey("maintenance_predictions.id"), nullable=True)
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    assigned_to_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(180))
    description: Mapped[str] = mapped_column(Text)
    priority: Mapped[str] = mapped_column(String(24), index=True)
    status: Mapped[str] = mapped_column(String(24), default="open", index=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class RepairVerification(TimestampMixin, Base):
    __tablename__ = "repair_verifications"
    id: Mapped[int] = mapped_column(primary_key=True)
    maintenance_request_id: Mapped[int] = mapped_column(ForeignKey("maintenance_requests.id"), index=True)
    verifier_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    before_image_id: Mapped[int | None] = mapped_column(ForeignKey("image_assets.id"), nullable=True)
    after_image_id: Mapped[int | None] = mapped_column(ForeignKey("image_assets.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(32), index=True)
    notes: Mapped[str] = mapped_column(Text, default="")
    comparison: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)


class Alert(TimestampMixin, Base):
    __tablename__ = "alerts"
    id: Mapped[int] = mapped_column(primary_key=True)
    segment_id: Mapped[int | None] = mapped_column(ForeignKey("road_segments.id"), nullable=True, index=True)
    device_id: Mapped[int | None] = mapped_column(ForeignKey("devices.id"), nullable=True, index=True)
    alert_type: Mapped[str] = mapped_column(String(40), index=True)
    severity: Mapped[str] = mapped_column(String(24), index=True)
    status: Mapped[str] = mapped_column(String(24), default="open", index=True)
    message: Mapped[str] = mapped_column(Text)
    acknowledged_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ActivityLog(Base):
    __tablename__ = "activity_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    actor_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    actor_device_id: Mapped[int | None] = mapped_column(ForeignKey("devices.id"), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(100), index=True)
    entity_type: Mapped[str] = mapped_column(String(80), index=True)
    entity_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    details: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, index=True)
