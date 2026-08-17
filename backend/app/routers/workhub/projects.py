from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Header
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.core.security import decode_access_token, RoleChecker
from backend.app.models.models import Project, User, AuditLog

router = APIRouter(prefix="/projects", tags=["WorkHub Projects"])

class ProjectCreate(BaseModel):
    name: str
    description: Optional[str] = ""
    status: Optional[str] = "ACTIVE"

class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None

class ProjectResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    owner_id: int
    owner_name: Optional[str]
    status: str
    created_at: str

def get_current_user_token(authorization: Optional[str] = Header(None)) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "MISSING_TOKEN", "message": "Authentication token required"}
        )
    token = authorization.split(" ")[1]
    return decode_access_token(token)

@router.get("", response_model=List[ProjectResponse])
def list_projects(
    token_user: dict = Depends(get_current_user_token),
    db: Session = Depends(get_db)
):
    role = token_user.get("role", "EMPLOYEE").upper()
    user_id = token_user.get("user_id")

    if role in ["ADMIN", "MANAGER"]:
        projects = db.query(Project).all()
    else:
        # EMPLOYEE sees active projects and their own
        projects = db.query(Project).filter(
            (Project.status == "ACTIVE") | (Project.owner_id == user_id)
        ).all()

    result = []
    for p in projects:
        owner = db.query(User).filter(User.id == p.owner_id).first()
        result.append({
            "id": p.id,
            "name": p.name,
            "description": p.description or "",
            "owner_id": p.owner_id,
            "owner_name": owner.full_name if owner else "Unknown",
            "status": p.status,
            "created_at": p.created_at.isoformat() if p.created_at else ""
        })
    return result

@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(
    project_id: int,
    token_user: dict = Depends(get_current_user_token),
    db: Session = Depends(get_db)
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "PROJECT_NOT_FOUND", "message": f"Project with ID {project_id} does not exist"}
        )
    owner = db.query(User).filter(User.id == project.owner_id).first()
    return {
        "id": project.id,
        "name": project.name,
        "description": project.description or "",
        "owner_id": project.owner_id,
        "owner_name": owner.full_name if owner else "Unknown",
        "status": project.status,
        "created_at": project.created_at.isoformat() if project.created_at else ""
    }

@router.post("", status_code=status.HTTP_201_CREATED, response_model=ProjectResponse)
def create_project(
    payload: ProjectCreate,
    token_user: dict = Depends(get_current_user_token),
    db: Session = Depends(get_db)
):
    role = token_user.get("role", "EMPLOYEE").upper()
    if role not in ["ADMIN", "MANAGER"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "Only ADMIN and MANAGER can create projects"}
        )

    if not payload.name or not payload.name.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_NAME", "message": "Project name cannot be empty"}
        )

    user_id = token_user.get("user_id")
    new_project = Project(
        name=payload.name.strip(),
        description=payload.description or "",
        owner_id=user_id,
        status=payload.status or "ACTIVE"
    )
    db.add(new_project)
    db.commit()
    db.refresh(new_project)

    user = db.query(User).filter(User.id == user_id).first()
    return {
        "id": new_project.id,
        "name": new_project.name,
        "description": new_project.description,
        "owner_id": new_project.owner_id,
        "owner_name": user.full_name if user else "Unknown",
        "status": new_project.status,
        "created_at": new_project.created_at.isoformat()
    }

@router.put("/{project_id}", response_model=ProjectResponse)
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    token_user: dict = Depends(get_current_user_token),
    db: Session = Depends(get_db)
):
    role = token_user.get("role", "EMPLOYEE").upper()
    if role not in ["ADMIN", "MANAGER"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "Only ADMIN and MANAGER can update projects"}
        )

    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "PROJECT_NOT_FOUND", "message": f"Project with ID {project_id} not found"}
        )

    if payload.name is not None:
        if not payload.name.strip():
            raise HTTPException(status_code=400, detail={"code": "INVALID_NAME", "message": "Project name cannot be empty"})
        project.name = payload.name.strip()
    if payload.description is not None:
        project.description = payload.description
    if payload.status is not None:
        project.status = payload.status

    db.commit()
    db.refresh(project)
    owner = db.query(User).filter(User.id == project.owner_id).first()
    return {
        "id": project.id,
        "name": project.name,
        "description": project.description,
        "owner_id": project.owner_id,
        "owner_name": owner.full_name if owner else "Unknown",
        "status": project.status,
        "created_at": project.created_at.isoformat()
    }

@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: int,
    token_user: dict = Depends(get_current_user_token),
    db: Session = Depends(get_db)
):
    role = token_user.get("role", "EMPLOYEE").upper()
    if role != "ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "Only ADMIN can delete projects"}
        )

    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "PROJECT_NOT_FOUND", "message": f"Project with ID {project_id} not found"}
        )

    db.delete(project)
    db.commit()
    return None
