"""Maintenance baseline and optional versioned scikit-learn predictor."""

from dataclasses import asdict, dataclass
from datetime import UTC, datetime
import json
from pathlib import Path
from typing import Any


FEATURES = (
    "mean_fused_score",
    "max_fused_score",
    "detection_count_30d",
    "repeat_count",
    "days_since_maintenance",
)


@dataclass(frozen=True)
class MaintenanceFeatures:
    mean_fused_score: float
    max_fused_score: float
    detection_count_30d: int
    repeat_count: int
    days_since_maintenance: int

    def vector(self) -> list[float]:
        return [float(getattr(self, name)) for name in FEATURES]


@dataclass(frozen=True)
class MaintenanceDecision:
    method: str
    risk_score: float
    risk_level: str
    recommended_action: str
    model_version: str | None = None


def _level(score: float) -> tuple[str, str]:
    if score >= 0.75:
        return "critical", "Inspect immediately and schedule emergency repair"
    if score >= 0.5:
        return "high", "Schedule inspection within 7 days"
    if score >= 0.25:
        return "moderate", "Monitor and inspect within 30 days"
    return "low", "Continue routine monitoring"


def rule_baseline(features: MaintenanceFeatures) -> MaintenanceDecision:
    """Always-available transparent baseline with bounded component weights."""
    score = (
        max(0.0, min(1.0, features.mean_fused_score)) * 0.25
        + max(0.0, min(1.0, features.max_fused_score)) * 0.30
        + min(max(features.detection_count_30d, 0) / 20.0, 1.0) * 0.20
        + min(max(features.repeat_count, 0) / 10.0, 1.0) * 0.15
        + min(max(features.days_since_maintenance, 0) / 730.0, 1.0) * 0.10
    )
    score = round(score, 6)
    level, action = _level(score)
    return MaintenanceDecision("rule_baseline", score, level, action)


class MaintenancePredictor:
    """Load a persisted sklearn artifact lazily, otherwise use the baseline."""

    def __init__(self, artifact_path: str | Path | None):
        self.artifact_path = Path(artifact_path).resolve() if artifact_path else None
        self._artifact: dict[str, Any] | None = None

    def _load(self) -> dict[str, Any] | None:
        if self._artifact is not None:
            return self._artifact
        if not self.artifact_path or not self.artifact_path.is_file():
            return None
        try:
            import joblib
            import sklearn  # noqa: F401
        except ImportError:
            return None
        artifact = joblib.load(self.artifact_path)
        required = {"pipeline", "version", "features", "provenance"}
        if not isinstance(artifact, dict) or not required.issubset(artifact):
            raise ValueError("Invalid maintenance model artifact")
        if tuple(artifact["features"]) != FEATURES:
            raise ValueError("Maintenance model feature contract mismatch")
        self._artifact = artifact
        return artifact

    def predict(self, features: MaintenanceFeatures) -> MaintenanceDecision:
        artifact = self._load()
        if artifact is None:
            return rule_baseline(features)
        pipeline = artifact["pipeline"]
        probabilities = pipeline.predict_proba([features.vector()])[0]
        classes = list(pipeline.classes_)
        positive_index = classes.index(1) if 1 in classes else len(classes) - 1
        score = round(float(probabilities[positive_index]), 6)
        level, action = _level(score)
        return MaintenanceDecision("random_forest", score, level, action, artifact["version"])


def build_model_card(version: str, metrics: dict[str, Any], provenance: str) -> dict[str, Any]:
    return {
        "version": version,
        "created_at": datetime.now(UTC).isoformat(),
        "model": "RandomForestClassifier",
        "features": list(FEATURES),
        "metrics": metrics,
        "provenance": provenance,
        "limitations": [
            "Synthetic demonstration data does not establish real-world performance.",
            "Predictions require field validation before operational decisions.",
        ],
    }
