from typing import List, Optional
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Header
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.core.security import decode_access_token
from backend.app.models.models import Comment, Task, User

router = APIRouter(prefix="", tags=["WorkHub Comments"])

class CommentCreate(BaseModel):
    content: str

class CommentResponse(BaseModel):
    id: int
    task_id: int
    author_id: int
    author_name: str
    content: str
    created_at: str

def get_current_user_token(authorization: Optional[str] = Header(None)) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "MISSING_TOKEN", "message": "Authentication token required"}
        )
    token = authorization.split(" ")[1]
    return decode_access_token(token)

@router.get("/tasks/{task_id}/comments", response_model=List[CommentResponse])
def list_comments_for_task(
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

    comments = db.query(Comment).filter(Comment.task_id == task_id).order_by(Comment.created_at.asc()).all()
    results = []
    for c in comments:
        author = db.query(User).filter(User.id == c.author_id).first()
        results.append({
            "id": c.id,
            "task_id": c.task_id,
            "author_id": c.author_id,
            "author_name": author.full_name if author else "Unknown User",
            "content": c.content,
            "created_at": c.created_at.isoformat() if c.created_at else ""
        })
    return results

@router.post("/tasks/{task_id}/comments", status_code=status.HTTP_201_CREATED, response_model=CommentResponse)
def add_comment(
    task_id: int,
    payload: CommentCreate,
    token_user: dict = Depends(get_current_user_token),
    db: Session = Depends(get_db)
):
    # 1. Empty comment check
    if not payload.content or not payload.content.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "EMPTY_COMMENT", "message": "Comment content cannot be empty"}
        )

    # 2. Maximum length check (> 2000 chars)
    if len(payload.content) > 2000:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "COMMENT_TOO_LONG", "message": "Comment exceeds maximum allowed length of 2000 characters"}
        )

    # 3. Task existence check
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "TASK_NOT_FOUND", "message": f"Task with ID {task_id} not found"}
        )

    user_id = token_user.get("user_id")

    # 4. Duplicate submission check (same user, same task, same content within 5 seconds)
    cutoff = datetime.now(timezone.utc) - timedelta(seconds=5)
    duplicate = db.query(Comment).filter(
        Comment.task_id == task_id,
        Comment.author_id == user_id,
        Comment.content == payload.content.strip(),
        Comment.created_at >= cutoff
    ).first()
    if duplicate:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "DUPLICATE_SUBMISSION", "message": "Duplicate comment detected within short timeframe"}
        )

    new_comment = Comment(
        task_id=task_id,
        author_id=user_id,
        content=payload.content.strip()
    )
    db.add(new_comment)
    db.commit()
    db.refresh(new_comment)

    author = db.query(User).filter(User.id == user_id).first()
    return {
        "id": new_comment.id,
        "task_id": new_comment.task_id,
        "author_id": new_comment.author_id,
        "author_name": author.full_name if author else "Unknown User",
        "content": new_comment.content,
        "created_at": new_comment.created_at.isoformat()
    }
