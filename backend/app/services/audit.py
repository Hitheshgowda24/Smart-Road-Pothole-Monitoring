"""Activity logging helper."""

from sqlalchemy.orm import Session

from ..models import ActivityLog


def log_activity(db: Session, action: str, entity_type: str, entity_id: int | str | None = None, *, user_id: int | None = None, device_id: int | None = None, details: dict | None = None) -> None:
    db.add(ActivityLog(actor_user_id=user_id, actor_device_id=device_id, action=action, entity_type=entity_type, entity_id=str(entity_id) if entity_id is not None else None, details=details))
