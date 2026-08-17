from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Header, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from backend.app.core.database import get_db
from backend.app.core.security import decode_access_token
from backend.app.models.models import Task, Project, User, Notification

router = APIRouter(prefix="/tasks", tags=["WorkHub Tasks"])

class TaskCreate(BaseModel):
    title: str
    description: Optional[str] = ""
    project_id: int
    assigned_to_id: Optional[int] = None
    priority: Optional[str] = "MEDIUM" # LOW, MEDIUM, HIGH, CRITICAL
    status: Optional[str] = "TODO"      # TODO, IN_PROGRESS, DONE

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[str] = None
    status: Optional[str] = None
    assigned_to_id: Optional[int] = None

class TaskResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    project_id: int
    project_name: Optional[str]
    assigned_to_id: Optional[int]
    assigned_to_name: Optional[str]
    priority: str
    status: str
    created_at: str
    updated_at: str

def get_current_user_token(authorization: Optional[str] = Header(None)) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "MISSING_TOKEN", "message": "Authentication token required"}
        )
    token = authorization.split(" ")[1]
    return decode_access_token(token)

@router.get("", response_model=List[TaskResponse])
def list_tasks(
    project_id: Optional[int] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    token_user: dict = Depends(get_current_user_token),
    db: Session = Depends(get_db)
):
    query = db.query(Task)
    if project_id:
        query = query.filter(Task.project_id == project_id)
    if status_filter:
        query = query.filter(Task.status == status_filter.upper())
    
    tasks = query.order_by(Task.created_at.desc()).all()
    results = []
    for t in tasks:
        p = db.query(Project).filter(Project.id == t.project_id).first()
        u = db.query(User).filter(User.id == t.assigned_to_id).first() if t.assigned_to_id else None
        results.append({
            "id": t.id,
            "title": t.title,
            "description": t.description or "",
            "project_id": t.project_id,
            "project_name": p.name if p else "Unknown",
            "assigned_to_id": t.assigned_to_id,
            "assigned_to_name": u.full_name if u else "Unassigned",
            "priority": t.priority,
            "status": t.status,
            "created_at": t.created_at.isoformat() if t.created_at else "",
            "updated_at": t.updated_at.isoformat() if t.updated_at else ""
        })
    return results

@router.get("/{task_id}", response_model=TaskResponse)
def get_task(
    task_id: int,
    token_user: dict = Depends(get_current_user_token),
    db: Session = Depends(get_db)
):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "TASK_NOT_FOUND", "message": f"Task with ID {task_id} not found"}
        )
    p = db.query(Project).filter(Project.id == task.project_id).first()
    u = db.query(User).filter(User.id == task.assigned_to_id).first() if task.assigned_to_id else None
    return {
        "id": task.id,
        "title": task.title,
        "description": task.description or "",
        "project_id": task.project_id,
        "project_name": p.name if p else "Unknown",
        "assigned_to_id": task.assigned_to_id,
        "assigned_to_name": u.full_name if u else "Unassigned",
        "priority": task.priority,
        "status": task.status,
        "created_at": task.created_at.isoformat() if task.created_at else "",
        "updated_at": task.updated_at.isoformat() if task.updated_at else ""
    }

@router.post("", status_code=status.HTTP_201_CREATED, response_model=TaskResponse)
def create_task(
    payload: TaskCreate,
    token_user: dict = Depends(get_current_user_token),
    db: Session = Depends(get_db)
):
    if not payload.title or not payload.title.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_TITLE", "message": "Task title cannot be empty"}
        )

    # Validate project exists
    project = db.query(Project).filter(Project.id == payload.project_id).first()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_PROJECT", "message": f"Foreign Key constraint: Project ID {payload.project_id} does not exist"}
        )

    new_task = Task(
        title=payload.title.strip(),
        description=payload.description or "",
        project_id=payload.project_id,
        assigned_to_id=payload.assigned_to_id,
        priority=payload.priority.upper() if payload.priority else "MEDIUM",
        status=payload.status.upper() if payload.status else "TODO"
    )
    db.add(new_task)
    db.commit()
    db.refresh(new_task)

    # Notification for assigned user
    if new_task.assigned_to_id:
        notif = Notification(
            user_id=new_task.assigned_to_id,
            title="New Task Assigned",
            message=f"You have been assigned task '{new_task.title}' in project '{project.name}'",
            type="TASK"
        )
        db.add(notif)
        db.commit()

    u = db.query(User).filter(User.id == new_task.assigned_to_id).first() if new_task.assigned_to_id else None
    return {
        "id": new_task.id,
        "title": new_task.title,
        "description": new_task.description,
        "project_id": new_task.project_id,
        "project_name": project.name,
        "assigned_to_id": new_task.assigned_to_id,
        "assigned_to_name": u.full_name if u else "Unassigned",
        "priority": new_task.priority,
        "status": new_task.status,
        "created_at": new_task.created_at.isoformat(),
        "updated_at": new_task.updated_at.isoformat()
    }

@router.put("/{task_id}", response_model=TaskResponse)
def update_task(
    task_id: int,
    payload: TaskUpdate,
    token_user: dict = Depends(get_current_user_token),
    db: Session = Depends(get_db)
):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "TASK_NOT_FOUND", "message": f"Task with ID {task_id} not found"}
        )

    if payload.title is not None:
        if not payload.title.strip():
            raise HTTPException(status_code=400, detail={"code": "INVALID_TITLE", "message": "Task title cannot be empty"})
        task.title = payload.title.strip()
    if payload.description is not None:
        task.description = payload.description
    if payload.priority is not None:
        task.priority = payload.priority.upper()
    if payload.status is not None:
        task.status = payload.status.upper()
    if payload.assigned_to_id is not None:
        task.assigned_to_id = payload.assigned_to_id

    db.commit()
    db.refresh(task)

    p = db.query(Project).filter(Project.id == task.project_id).first()
    u = db.query(User).filter(User.id == task.assigned_to_id).first() if task.assigned_to_id else None
    return {
        "id": task.id,
        "title": task.title,
        "description": task.description,
        "project_id": task.project_id,
        "project_name": p.name if p else "Unknown",
        "assigned_to_id": task.assigned_to_id,
        "assigned_to_name": u.full_name if u else "Unassigned",
        "priority": task.priority,
        "status": task.status,
        "created_at": task.created_at.isoformat(),
        "updated_at": task.updated_at.isoformat()
    }

@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: int,
    token_user: dict = Depends(get_current_user_token),
    db: Session = Depends(get_db)
):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "TASK_NOT_FOUND", "message": f"Task with ID {task_id} not found"}
        )
    db.delete(task)
    db.commit()
    return None
