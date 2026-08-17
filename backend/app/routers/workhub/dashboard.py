from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Header
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.core.security import decode_access_token
from backend.app.middleware.chaos import ACTIVE_CHAOS
from backend.app.models.models import Project, Task, Notification, User

router = APIRouter(prefix="/dashboard", tags=["WorkHub Dashboard"])

def get_current_user_token(authorization: Optional[str] = Header(None)) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "MISSING_TOKEN", "message": "Authentication token required"}
        )
    token = authorization.split(" ")[1]
    return decode_access_token(token)

@router.get("")
@router.get("/summary")
def get_dashboard_summary(
    token_user: dict = Depends(get_current_user_token),
    db: Session = Depends(get_db)
):
    user_id = token_user.get("user_id")
    user = db.query(User).filter(User.id == user_id).first()

    total_projects = db.query(Project).count()
    open_tasks = db.query(Task).filter(Task.status != "DONE").count()
    completed_tasks = db.query(Task).filter(Task.status == "DONE").count()
    unread_notifs = db.query(Notification).filter(
        Notification.user_id == user_id,
        Notification.is_read == False
    ).count()

    recent_tasks = db.query(Task).order_by(Task.created_at.desc()).limit(5).all()
    recent_activity = [
        {
            "id": t.id,
            "title": t.title,
            "status": t.status,
            "priority": t.priority,
            "created_at": t.created_at.isoformat() if t.created_at else ""
        }
        for t in recent_tasks
    ]

    response_dict = {
        "user_name": user.full_name if user else "User",
        "user_email": user.email if user else "",
        "user_role": user.role if user else "EMPLOYEE",
        "total_projects": total_projects,
        "open_tasks": open_tasks,
        "completed_tasks": completed_tasks,
        "unread_notifications": unread_notifs,
        "recent_activity": recent_activity
    }

    # CONTRACT REGRESSION DEMO:
    # Normally contract expects "userId"
    # When contract_mismatch chaos is active: mutate response by renaming "userId" to "id"
    if ACTIVE_CHAOS.get("contract_mismatch"):
        response_dict["id"] = user_id # Mutated key (missing expected "userId"!)
    else:
        response_dict["userId"] = user_id # Normal schema compliant key

    return JSONResponse(content=response_dict)
