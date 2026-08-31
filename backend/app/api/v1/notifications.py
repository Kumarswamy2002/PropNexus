from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Optional, List
from backend.app.core.database import get_db
from backend.app.models.audit import NotificationRecord

router = APIRouter(prefix="/notifications", tags=["Notification Center"])

@router.get("")
def list_notifications(user_id: Optional[str] = None, unread_only: bool = False, db: Session = Depends(get_db)):
    query = db.query(NotificationRecord)
    if user_id:
        query = query.filter(NotificationRecord.user_id == user_id)
    if unread_only:
        query = query.filter(NotificationRecord.is_read == False)

    notifs = query.order_by(NotificationRecord.created_at.desc()).limit(50).all()
    unread_count = db.query(NotificationRecord).filter(
        NotificationRecord.user_id == user_id if user_id else True,
        NotificationRecord.is_read == False
    ).count()

    return {
        "unread_count": unread_count,
        "notifications": [{
            "id": n.id,
            "title": n.title,
            "message": n.message,
            "notification_type": n.notification_type,
            "category": n.category,
            "is_read": n.is_read,
            "created_at": n.created_at.isoformat() if n.created_at else None
        } for n in notifs]
    }

@router.put("/{notif_id}/read")
def mark_notification_read(notif_id: str, db: Session = Depends(get_db)):
    notif = db.query(NotificationRecord).filter(NotificationRecord.id == notif_id).first()
    if notif:
        notif.is_read = True
        db.commit()
    return {"message": "Notification marked as read"}

@router.put("/mark-all-read")
def mark_all_notifications_read(user_id: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(NotificationRecord)
    if user_id:
        query = query.filter(NotificationRecord.user_id == user_id)
    query.update({NotificationRecord.is_read: True})
    db.commit()
    return {"message": "All notifications marked as read"}
