"""Shared deterministic severity classification."""

from enum import StrEnum


class Severity(StrEnum):
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    CRITICAL = "critical"


def classify_severity(score: float) -> Severity:
    """Map a normalized score to a stable severity band."""
    score = max(0.0, min(1.0, float(score)))
    if score < 0.25:
        return Severity.LOW
    if score < 0.5:
        return Severity.MODERATE
    if score < 0.75:
        return Severity.HIGH
    return Severity.CRITICAL
