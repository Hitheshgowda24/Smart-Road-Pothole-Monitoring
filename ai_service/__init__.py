"""Smart-road AI modules with optional heavy dependencies loaded lazily."""

from .fusion import FusionInput, FusionResult, fuse_evidence
from .severity import Severity, classify_severity

__all__ = ["FusionInput", "FusionResult", "Severity", "classify_severity", "fuse_evidence"]
