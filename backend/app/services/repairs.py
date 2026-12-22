"""Repair before/after comparison using persisted real detections."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import Detection

# Verification is deliberately conservative. A lower score alone is not proof of repair.
VERIFIED_BEFORE_MIN = 0.60
VERIFIED_AFTER_MAX = 0.25
VERIFIED_ABSOLUTE_REDUCTION_MIN = 0.35
VERIFIED_RELATIVE_REDUCTION_MIN = 0.50
PARTIAL_ABSOLUTE_REDUCTION_MIN = 0.10
PARTIAL_RELATIVE_REDUCTION_MIN = 0.20
DAMAGE_REMAINS_MIN = 0.40


def compare_images(db: Session, before_image_id: int | None, after_image_id: int | None) -> dict:
    if before_image_id is None or after_image_id is None:
        return {
            "status": "manual_inspection_required",
            "reason": "Both before and after uploaded image IDs are required",
        }

    before = db.scalar(select(func.max(Detection.fused_score)).where(Detection.image_id == before_image_id))
    after = db.scalar(select(func.max(Detection.fused_score)).where(Detection.image_id == after_image_id))
    if before is None or after is None:
        return {
            "status": "manual_inspection_required",
            "reason": "Both images require stored model detections with fused scores",
        }

    before_score = float(before)
    after_score = float(after)
    reduction = before_score - after_score
    relative_reduction = reduction / before_score if before_score > 0 else 0.0
    result = {
        "before_max_fused_score": round(before_score, 6),
        "after_max_fused_score": round(after_score, 6),
        "absolute_reduction": round(reduction, 6),
        "relative_reduction": round(relative_reduction, 6),
    }

    if (
        before_score >= VERIFIED_BEFORE_MIN
        and after_score <= VERIFIED_AFTER_MAX
        and reduction >= VERIFIED_ABSOLUTE_REDUCTION_MIN
        and relative_reduction >= VERIFIED_RELATIVE_REDUCTION_MIN
    ):
        return {"status": "repair_verified", "reason": "Strong score reduction and low residual damage", **result}

    if reduction >= PARTIAL_ABSOLUTE_REDUCTION_MIN and relative_reduction >= PARTIAL_RELATIVE_REDUCTION_MIN:
        return {"status": "partially_improved", "reason": "Damage score improved but did not meet verification thresholds", **result}

    if after_score >= DAMAGE_REMAINS_MIN or after_score >= before_score:
        return {"status": "damage_still_detected", "reason": "Material damage remains in the after image", **result}

    return {"status": "manual_inspection_required", "reason": "Automated evidence is ambiguous", **result}
