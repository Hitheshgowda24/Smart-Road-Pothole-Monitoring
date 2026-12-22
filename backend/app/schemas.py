"""Pydantic request and response contracts."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int


class UserOut(ORMModel):
    id: int
    username: str
    role: str
    is_active: bool
    created_at: datetime


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=80, pattern=r"^[A-Za-z0-9_.-]+$")
    password: str = Field(min_length=10, max_length=128)
    role: Literal["admin", "maintenance"]


class SegmentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    start_latitude: float = Field(ge=-90, le=90)
    start_longitude: float = Field(ge=-180, le=180)
    end_latitude: float = Field(ge=-90, le=90)
    end_longitude: float = Field(ge=-180, le=180)
    length_meters: float | None = Field(default=None, gt=0)


class SegmentOut(ORMModel):
    id: int
    name: str
    start_latitude: float
    start_longitude: float
    end_latitude: float
    end_longitude: float
    length_meters: float | None
    status: str
    created_at: datetime


class DeviceCreate(BaseModel):
    device_uid: str = Field(min_length=3, max_length=80, pattern=r"^[A-Za-z0-9_-]+$")
    name: str = Field(min_length=1, max_length=120)
    segment_id: int | None = None
    firmware_version: str | None = Field(default=None, max_length=80)


class DeviceOut(ORMModel):
    id: int
    device_uid: str
    name: str
    segment_id: int | None
    is_active: bool
    state: str
    last_seen_at: datetime | None
    firmware_version: str | None
    created_at: datetime


class DeviceCreated(DeviceOut):
    api_key: str


class DeviceHeartbeat(BaseModel):
    firmware_version: str | None = Field(default=None, max_length=80)


class TelemetryCreate(BaseModel):
    idempotency_key: str = Field(min_length=8, max_length=128)
    observed_at: datetime
    acceleration_x_g: float = Field(ge=-32, le=32)
    acceleration_y_g: float = Field(ge=-32, le=32)
    acceleration_z_g: float = Field(ge=-32, le=32)
    gyro_x_dps: float = Field(ge=-4000, le=4000)
    gyro_y_dps: float = Field(ge=-4000, le=4000)
    gyro_z_dps: float = Field(ge=-4000, le=4000)
    speed_kph: float = Field(ge=0, le=300)
    distance_cm: float | None = Field(default=None, ge=0, le=100000)
    local_anomaly_score: float = Field(ge=0, le=1)
    simulated: bool = False

    @field_validator("observed_at")
    @classmethod
    def timezone_required(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("observed_at must include a timezone")
        return value


class TelemetryOut(ORMModel):
    id: int
    device_id: int
    segment_id: int | None
    idempotency_key: str
    observed_at: datetime
    received_at: datetime
    acceleration_x_g: float
    acceleration_y_g: float
    acceleration_z_g: float
    gyro_x_dps: float
    gyro_y_dps: float
    gyro_z_dps: float
    speed_kph: float
    distance_cm: float | None
    local_anomaly_score: float
    simulated: bool


class TelemetryIngestResponse(BaseModel):
    created: bool
    telemetry: TelemetryOut


class DetectionOut(ORMModel):
    id: int
    image_id: int
    segment_id: int | None
    class_code: str
    confidence: float
    x1: float
    y1: float
    x2: float
    y2: float
    vision_score: float | None
    sensor_score: float | None
    fused_score: float | None
    severity: str | None
    explanation: str | None
    is_real_model_output: bool
    created_at: datetime


class ImageResult(BaseModel):
    image_id: int
    status: str
    original_url: str
    annotated_url: str | None
    model_metadata: dict[str, Any] | None
    detections: list[DetectionOut]


class PredictionInput(BaseModel):
    segment_id: int
    mean_fused_score: float = Field(ge=0, le=1)
    max_fused_score: float = Field(ge=0, le=1)
    detection_count_30d: int = Field(ge=0)
    repeat_count: int = Field(ge=0)
    days_since_maintenance: int = Field(ge=0)
    simulated: bool = False


class PredictionOut(ORMModel):
    id: int
    segment_id: int
    method: str
    risk_score: float
    risk_level: str
    recommended_action: str
    model_version: str | None
    input_features: dict[str, Any]
    simulated: bool
    created_at: datetime


class MaintenanceRequestCreate(BaseModel):
    segment_id: int
    prediction_id: int | None = None
    assigned_to_id: int | None = None
    title: str = Field(min_length=1, max_length=180)
    description: str = Field(min_length=1, max_length=5000)
    priority: Literal["low", "moderate", "high", "critical"]


class MaintenanceStatusUpdate(BaseModel):
    status: Literal["open", "assigned", "in_progress", "completed", "cancelled"]


class MaintenanceRequestOut(ORMModel):
    id: int
    segment_id: int
    prediction_id: int | None
    created_by_id: int
    assigned_to_id: int | None
    title: str
    description: str
    priority: str
    status: str
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class RepairCreate(BaseModel):
    maintenance_request_id: int
    before_image_id: int
    after_image_id: int
    notes: str = Field(default="", max_length=5000)


class RepairOut(ORMModel):
    id: int
    maintenance_request_id: int
    verifier_id: int
    before_image_id: int | None
    after_image_id: int | None
    status: str
    notes: str
    comparison: dict[str, Any] | None
    created_at: datetime


class AlertOut(ORMModel):
    id: int
    segment_id: int | None
    device_id: int | None
    alert_type: str
    severity: str
    status: str
    message: str
    acknowledged_by_id: int | None
    acknowledged_at: datetime | None
    created_at: datetime


class ActivityOut(ORMModel):
    id: int
    actor_user_id: int | None
    actor_device_id: int | None
    action: str
    entity_type: str
    entity_id: str | None
    details: dict[str, Any] | None
    created_at: datetime
