from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Header
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.core.security import decode_access_token
from backend.app.middleware.chaos import ACTIVE_CHAOS
from backend.app.models.models import User, Project, Task, AuditLog

router = APIRouter(prefix="/admin", tags=["WorkHub Admin & RBAC"])

class UserAdminResponse(BaseModel):
    id: int
    email: str
    full_name: str
    role: str
    department: str
    is_active: bool
    created_at: str

def get_current_user_token(authorization: Optional[str] = Header(None)) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "MISSING_TOKEN", "message": "Authentication token required"}
        )
    token = authorization.split(" ")[1]
    return decode_access_token(token)

@router.get("/users", response_model=List[UserAdminResponse])
def get_all_users_admin(
    token_user: dict = Depends(get_current_user_token),
    db: Session = Depends(get_db)
):
    user_role = token_user.get("role", "EMPLOYEE").upper()

    # DEMO INJECTION CHECK:
    # If auth_leak is NOT active, strictly enforce ADMIN check (403 if not ADMIN)
    if not ACTIVE_CHAOS.get("auth_leak"):
        if user_role != "ADMIN":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "code": "AUTHORIZATION_FAILED",
                    "message": f"Access denied: User with role '{user_role}' is not authorized to access administrative user directory.",
                    "required_role": "ADMIN"
                }
            )
    else:
        # Chaos is active: BUG simulated! 200 OK leaks to EMPLOYEE/MANAGER!
        pass

    users = db.query(User).order_by(User.id.asc()).all()
    return [
        {
            "id": u.id,
            "email": u.email,
            "full_name": u.full_name,
            "role": u.role,
            "department": u.department,
            "is_active": u.is_active,
            "created_at": u.created_at.isoformat() if u.created_at else ""
        }
        for u in users
    ]

@router.get("/system-stats")
def get_system_stats(
    token_user: dict = Depends(get_current_user_token),
    db: Session = Depends(get_db)
):
    user_role = token_user.get("role", "EMPLOYEE").upper()
    if user_role != "ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "Only administrators can view system statistics"}
        )

    return {
        "total_users": db.query(User).count(),
        "total_projects": db.query(Project).count(),
        "total_tasks": db.query(Task).count(),
        "total_audit_logs": db.query(AuditLog).count()
    }
