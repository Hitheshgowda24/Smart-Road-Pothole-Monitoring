"""Interpretable, deterministic sensor/vision evidence fusion.

Missing modalities are omitted and weights are renormalized. They never count as
zero-valued contrary evidence.
"""

from dataclasses import asdict, dataclass
from math import sqrt

from .severity import Severity, classify_severity


@dataclass(frozen=True)
class FusionInput:
    visual_confidence: float | None = None
    acceleration_g: float | None = None
    gyro_dps: float | None = None
    speed_kph: float | None = None
    repeated_observations: int | None = None


@dataclass(frozen=True)
class FusionResult:
    vision_score: float | None
    sensor_score: float | None
    fused_score: float | None
    severity: Severity | None
    components: dict[str, float]
    explanation: str

    def as_dict(self) -> dict:
        value = asdict(self)
        value["severity"] = self.severity.value if self.severity else None
        return value


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, float(value)))


def fuse_evidence(data: FusionInput) -> FusionResult:
    """Fuse available evidence on a 0..1 scale with documented fixed weights.

    Sensor evidence combines acceleration above normal gravity, gyro magnitude,
    speed-aware vibration, and repeat count. Vision and sensor evidence receive
    equal modality weight when both exist.
    """
    components: dict[str, float] = {}
    vision = None
    if data.visual_confidence is not None:
        vision = _clamp(data.visual_confidence)
        components["visual_confidence"] = round(vision, 6)

    sensor_parts: list[tuple[float, float]] = []
    if data.acceleration_g is not None:
        accel = _clamp(abs(data.acceleration_g - 1.0) / 1.5)
        components["acceleration_anomaly"] = round(accel, 6)
        sensor_parts.append((accel, 0.40))
    if data.gyro_dps is not None:
        gyro = _clamp(abs(data.gyro_dps) / 250.0)
        components["gyro_anomaly"] = round(gyro, 6)
        sensor_parts.append((gyro, 0.20))
    if data.acceleration_g is not None and data.speed_kph is not None:
        # The same vibration is less diagnostic at high speed. A floor keeps
        # severe impacts meaningful while avoiding divide-by-zero behavior.
        speed_factor = max(0.35, 1.0 - _clamp(data.speed_kph / 140.0) * 0.45)
        vibration = _clamp(abs(data.acceleration_g - 1.0) / 1.2) * speed_factor
        components["speed_adjusted_vibration"] = round(vibration, 6)
        sensor_parts.append((vibration, 0.25))
    if data.repeated_observations is not None:
        repeat = _clamp(max(0, data.repeated_observations - 1) / 4.0)
        components["repeat_evidence"] = round(repeat, 6)
        sensor_parts.append((repeat, 0.15))

    sensor = None
    if sensor_parts:
        weight = sum(item[1] for item in sensor_parts)
        sensor = sum(value * item_weight for value, item_weight in sensor_parts) / weight

    available = [score for score in (vision, sensor) if score is not None]
    fused = sum(available) / len(available) if available else None
    severity = classify_severity(fused) if fused is not None else None
    modalities = []
    if vision is not None:
        modalities.append("vision")
    if sensor is not None:
        modalities.append("sensor")
    explanation = (
        f"Used {' and '.join(modalities)} evidence; missing modalities were omitted."
        if modalities
        else "No vision or sensor evidence was available."
    )
    return FusionResult(
        vision_score=round(vision, 6) if vision is not None else None,
        sensor_score=round(sensor, 6) if sensor is not None else None,
        fused_score=round(fused, 6) if fused is not None else None,
        severity=severity,
        components=components,
        explanation=explanation,
    )


def acceleration_magnitude_g(x: float, y: float, z: float) -> float:
    return sqrt(x * x + y * y + z * z)


def gyro_magnitude_dps(x: float, y: float, z: float) -> float:
    return sqrt(x * x + y * y + z * z)
