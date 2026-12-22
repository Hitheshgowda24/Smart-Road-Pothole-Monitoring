"""Standalone FastAPI boundary for vision, fusion, and maintenance inference."""

from __future__ import annotations

import base64
import hmac
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Annotated

from fastapi import Depends, FastAPI, File, Header, HTTPException, UploadFile, status
from pydantic import BaseModel, Field

from .fusion import FusionInput, fuse_evidence
from .maintenance import MaintenanceFeatures, MaintenancePredictor
from .vision import InvalidRDDModelError, ModelUnavailableError, UltralyticsRDDAdapter


class FusionRequest(BaseModel):
    visual_confidence: float | None = Field(default=None, ge=0, le=1)
    acceleration_g: float | None = Field(default=None, ge=0, le=64)
    gyro_dps: float | None = Field(default=None, ge=0, le=7000)
    speed_kph: float | None = Field(default=None, ge=0, le=300)
    repeated_observations: int | None = Field(default=None, ge=0, le=100000)


class MaintenanceRequest(BaseModel):
    mean_fused_score: float = Field(ge=0, le=1)
    max_fused_score: float = Field(ge=0, le=1)
    detection_count_30d: int = Field(ge=0)
    repeat_count: int = Field(ge=0)
    days_since_maintenance: int = Field(ge=0)


_IMAGE_SIGNATURES = {
    "image/jpeg": (b"\xff\xd8\xff",),
    "image/png": (b"\x89PNG\r\n\x1a\n",),
    "image/webp": (b"RIFF",),
}


def create_ai_app(
    *,
    weights_path: str | Path | None = None,
    maintenance_model_path: str | Path | None = None,
    service_key: str | None = None,
    max_upload_bytes: int = 8 * 1024 * 1024,
) -> FastAPI:
    weights_path = weights_path if weights_path is not None else os.getenv("RDD_WEIGHTS_PATH")
    maintenance_model_path = maintenance_model_path if maintenance_model_path is not None else os.getenv("MAINTENANCE_MODEL_PATH")
    service_key = service_key if service_key is not None else os.getenv("AI_SERVICE_KEY")
    if os.getenv("AI_SERVICE_ENVIRONMENT", "development").lower() == "production" and not service_key:
        raise RuntimeError("Production AI service requires AI_SERVICE_KEY")

    vision = UltralyticsRDDAdapter(weights_path)
    predictor = MaintenancePredictor(maintenance_model_path)
    app = FastAPI(title="Smart Road AI Service", version="1.0.0")

    def authorize(x_service_key: Annotated[str | None, Header(alias="X-Service-Key")] = None) -> None:
        if service_key and (not x_service_key or not hmac.compare_digest(x_service_key, service_key)):
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid service credential")

    @app.get("/health")
    def health() -> dict:
        return {
            "status": "ok",
            "vision_model": "available" if vision.available else "model_unavailable",
            "maintenance_model": "configured" if predictor.artifact_path and predictor.artifact_path.is_file() else "rule_baseline",
            "classes": ["D00", "D10", "D20", "D40"],
        }

    @app.post("/v1/fusion", dependencies=[Depends(authorize)])
    def fusion(payload: FusionRequest) -> dict:
        return fuse_evidence(FusionInput(**payload.model_dump())).as_dict()

    @app.post("/v1/maintenance/predict", dependencies=[Depends(authorize)])
    def maintenance(payload: MaintenanceRequest) -> dict:
        decision = predictor.predict(MaintenanceFeatures(**payload.model_dump()))
        return {
            "method": decision.method,
            "risk_score": decision.risk_score,
            "risk_level": decision.risk_level,
            "recommended_action": decision.recommended_action,
            "model_version": decision.model_version,
        }

    @app.post("/v1/detect", dependencies=[Depends(authorize)])
    async def detect(image: UploadFile = File(...)) -> dict:
        media_type = (image.content_type or "").lower()
        if media_type not in _IMAGE_SIGNATURES:
            raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Only JPEG, PNG, and WebP are accepted")
        content = await image.read(max_upload_bytes + 1)
        if not content or len(content) > max_upload_bytes:
            raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "Image is empty or exceeds the upload limit")
        if media_type == "image/webp":
            valid = content.startswith(b"RIFF") and content[8:12] == b"WEBP"
        else:
            valid = any(content.startswith(signature) for signature in _IMAGE_SIGNATURES[media_type])
        if not valid:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "File signature does not match the image media type")

        suffix = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}[media_type]
        with TemporaryDirectory(prefix="smart-road-ai-") as directory:
            input_path = Path(directory) / f"input{suffix}"
            output_path = Path(directory) / f"annotated{suffix}"
            input_path.write_bytes(content)
            try:
                result = vision.predict(input_path, output_path)
            except ModelUnavailableError as exc:
                return {"status": "model_unavailable", "detail": str(exc), "detections": [], "annotated_image_base64": None, "metadata": None}
            except InvalidRDDModelError as exc:
                raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc)) from exc
            annotated = base64.b64encode(output_path.read_bytes()).decode("ascii") if output_path.is_file() else None
            response = result.as_dict()
            response["annotated_image_base64"] = annotated
            response.pop("annotated_path", None)
            return response

    return app


app = create_ai_app()
