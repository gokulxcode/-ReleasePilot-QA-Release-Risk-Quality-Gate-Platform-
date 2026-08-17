import time
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query, Header
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import or_
from backend.app.core.database import get_db
from backend.app.core.security import decode_access_token
from backend.app.models.models import Project, Task, Comment, User

router = APIRouter(prefix="/search", tags=["WorkHub Search"])

class SearchResultItem(BaseModel):
    title: str
    type: str # PROJECT, TASK, COMMENT, USER
    description: str
    owner: str
    timestamp: str
    reference_id: int

class SearchResponse(BaseModel):
    query: str
    latency_ms: float
    total_results: int
    results: List[SearchResultItem]

def get_current_user_token(authorization: Optional[str] = Header(None)) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "MISSING_TOKEN", "message": "Authentication token required"}
        )
    token = authorization.split(" ")[1]
    return decode_access_token(token)

@router.get("", response_model=SearchResponse)
def search_all(
    q: Optional[str] = Query(None),
    token_user: dict = Depends(get_current_user_token),
    db: Session = Depends(get_db)
):
    start_time = time.perf_counter()

    # 1. Empty query validation
    if q is None or not q.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "EMPTY_SEARCH_QUERY", "message": "Search query parameter 'q' cannot be empty"}
        )

    term = f"%{q.strip()}%"
    results = []

    # 2. Search Projects
    projects = db.query(Project).filter(
        or_(Project.name.ilike(term), Project.description.ilike(term))
    ).limit(10).all()
    for p in projects:
        owner = db.query(User).filter(User.id == p.owner_id).first()
        results.append({
            "title": p.name,
            "type": "PROJECT",
            "description": p.description or f"Status: {p.status}",
            "owner": owner.full_name if owner else "Unknown",
            "timestamp": p.created_at.isoformat() if p.created_at else "",
            "reference_id": p.id
        })

    # 3. Search Tasks
    tasks = db.query(Task).filter(
        or_(Task.title.ilike(term), Task.description.ilike(term))
    ).limit(15).all()
    for t in tasks:
        assignee = db.query(User).filter(User.id == t.assigned_to_id).first() if t.assigned_to_id else None
        results.append({
            "title": t.title,
            "type": "TASK",
            "description": t.description or f"Priority: {t.priority}, Status: {t.status}",
            "owner": assignee.full_name if assignee else "Unassigned",
            "timestamp": t.created_at.isoformat() if t.created_at else "",
            "reference_id": t.id
        })

    # 4. Search Comments
    comments = db.query(Comment).filter(Comment.content.ilike(term)).limit(10).all()
    for c in comments:
        author = db.query(User).filter(User.id == c.author_id).first()
        results.append({
            "title": f"Comment on Task #{c.task_id}",
            "type": "COMMENT",
            "description": c.content[:120] + ("..." if len(c.content) > 120 else ""),
            "owner": author.full_name if author else "Unknown",
            "timestamp": c.created_at.isoformat() if c.created_at else "",
            "reference_id": c.task_id
        })

    # 5. Search Users
    users = db.query(User).filter(
        or_(User.full_name.ilike(term), User.email.ilike(term), User.department.ilike(term))
    ).limit(5).all()
    for u in users:
        results.append({
            "title": u.full_name,
            "type": "USER",
            "description": f"Role: {u.role} | Department: {u.department} | Email: {u.email}",
            "owner": u.email,
            "timestamp": u.created_at.isoformat() if u.created_at else "",
            "reference_id": u.id
        })

    latency_ms = round((time.perf_counter() - start_time) * 1000, 2)

    return {
        "query": q.strip(),
        "latency_ms": latency_ms,
        "total_results": len(results),
        "results": results
    }
