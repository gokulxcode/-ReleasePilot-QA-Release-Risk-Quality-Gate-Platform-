from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Header
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.core.security import decode_access_token
from backend.app.models.models import Notification

router = APIRouter(prefix="/notifications", tags=["WorkHub Notifications"])

class NotificationResponse(BaseModel):
    id: int
    title: str
    message: str
    is_read: bool
    type: str
    created_at: str

def get_current_user_token(authorization: Optional[str] = Header(None)) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "MISSING_TOKEN", "message": "Authentication token required"}
        )
    token = authorization.split(" ")[1]
    return decode_access_token(token)

@router.get("", response_model=List[NotificationResponse])
def get_user_notifications(
    token_user: dict = Depends(get_current_user_token),
    db: Session = Depends(get_db)
):
    user_id = token_user.get("user_id")
    notifs = db.query(Notification).filter(
        Notification.user_id == user_id
    ).order_by(Notification.created_at.desc()).limit(20).all()

    return [
        {
            "id": n.id,
            "title": n.title,
            "message": n.message,
            "is_read": n.is_read,
            "type": n.type,
            "created_at": n.created_at.isoformat() if n.created_at else ""
        }
        for n in notifs
    ]

@router.put("/{notification_id}/read")
def mark_notification_as_read(
    notification_id: int,
    token_user: dict = Depends(get_current_user_token),
    db: Session = Depends(get_db)
):
    user_id = token_user.get("user_id")
    notif = db.query(Notification).filter(
        Notification.id == notification_id,
        Notification.user_id == user_id
    ).first()
    if not notif:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Notification not found"})
    
    notif.is_read = True
    db.commit()
    return {"status": "SUCCESS", "message": "Notification marked as read"}
