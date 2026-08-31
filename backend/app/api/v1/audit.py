from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import Optional
from backend.app.core.database import get_db
from backend.app.models.audit import ImmutableAuditLog

router = APIRouter(prefix="/audit", tags=["Immutable Audit Trail"])

@router.get("/logs")
def list_audit_logs(
    entity_type: Optional[str] = None,
    action: Optional[str] = None,
    user_id: Optional[str] = None,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    query = db.query(ImmutableAuditLog)
    if entity_type:
        query = query.filter(ImmutableAuditLog.entity_type == entity_type)
    if action:
        query = query.filter(ImmutableAuditLog.action == action)
    if user_id:
        query = query.filter(ImmutableAuditLog.user_id == user_id)

    logs = query.order_by(ImmutableAuditLog.created_at.desc()).limit(limit).all()
    return [{
        "id": l.id,
        "action": l.action,
        "entity_type": l.entity_type,
        "entity_id": l.entity_id,
        "user_name": l.user_name,
        "previous_value": l.previous_value,
        "new_value": l.new_value,
        "ip_address": l.ip_address,
        "created_at": l.created_at.isoformat() if l.created_at else None
    } for l in logs]
