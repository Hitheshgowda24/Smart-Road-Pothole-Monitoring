from ai_service.fusion import FusionInput, fuse_evidence
from ai_service.severity import Severity, classify_severity


def test_missing_modality_is_omitted_not_zero():
    vision = fuse_evidence(FusionInput(visual_confidence=0.8))
    assert vision.vision_score == 0.8
    assert vision.sensor_score is None
    assert vision.fused_score == 0.8
    assert vision.severity == Severity.CRITICAL


def test_sensor_only_and_no_evidence():
    sensor = fuse_evidence(FusionInput(acceleration_g=2.5, gyro_dps=250, speed_kph=20, repeated_observations=5))
    assert sensor.vision_score is None and sensor.sensor_score is not None
    assert sensor.fused_score == sensor.sensor_score
    empty = fuse_evidence(FusionInput())
    assert empty.fused_score is None and empty.severity is None


def test_conflicting_modalities_are_deterministic_average():
    result = fuse_evidence(FusionInput(visual_confidence=1.0, acceleration_g=1.0, gyro_dps=0, speed_kph=0, repeated_observations=1))
    assert result.sensor_score == 0
    assert result.fused_score == 0.5
    assert result.severity == Severity.HIGH


def test_severity_boundaries():
    assert classify_severity(-1) == Severity.LOW
    assert classify_severity(0.25) == Severity.MODERATE
    assert classify_severity(0.5) == Severity.HIGH
    assert classify_severity(0.75) == Severity.CRITICAL
    assert classify_severity(2) == Severity.CRITICAL
