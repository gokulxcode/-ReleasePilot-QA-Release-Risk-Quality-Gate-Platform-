import json
import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.models.models import Defect, Release

router = APIRouter(prefix="/defects", tags=["ReleasePilot Defect Management"])

class DefectCreate(BaseModel):
    title: str
    severity: str # LOW, MEDIUM, HIGH, CRITICAL
    priority: str # LOW, MEDIUM, HIGH, CRITICAL
    module: str
    environment: Optional[str] = "STAGING"
    steps_to_reproduce: str
    expected_result: str
    actual_result: str
    root_cause: Optional[str] = ""
    evidence: Optional[dict] = None
    release_id: Optional[int] = None

class DefectUpdate(BaseModel):
    title: Optional[str] = None
    severity: Optional[str] = None
    priority: Optional[str] = None
    status: Optional[str] = None # OPEN, IN_PROGRESS, FIXED, RETEST, CLOSED, REOPENED
    root_cause: Optional[str] = None

class DefectResponse(BaseModel):
    id: int
    bug_id: str
    title: str
    severity: str
    priority: str
    module: str
    environment: str
    steps_to_reproduce: str
    expected_result: str
    actual_result: str
    root_cause: Optional[str]
    status: str
    release_version: Optional[str]
    created_at: str

@router.get("", response_model=List[DefectResponse])
def list_defects(
    status_filter: Optional[str] = None,
    severity: Optional[str] = None,
    module: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(Defect)
    if status_filter:
        query = query.filter(Defect.status == status_filter.upper())
    if severity:
        query = query.filter(Defect.severity == severity.upper())
    if module:
        query = query.filter(Defect.module == module.upper())

    defects = query.order_by(Defect.created_at.desc()).all()
    results = []
    for d in defects:
        rel = db.query(Release).filter(Release.id == d.release_id).first() if d.release_id else None
        results.append({
            "id": d.id,
            "bug_id": d.bug_id,
            "title": d.title,
            "severity": d.severity,
            "priority": d.priority,
            "module": d.module,
            "environment": d.environment,
            "steps_to_reproduce": d.steps_to_reproduce,
            "expected_result": d.expected_result,
            "actual_result": d.actual_result,
            "root_cause": d.root_cause,
            "status": d.status,
            "release_version": rel.version if rel else "v2.4.0",
            "created_at": d.created_at.isoformat() if d.created_at else ""
        })
    return results

@router.get("/{bug_id}", response_model=DefectResponse)
def get_defect(bug_id: str, db: Session = Depends(get_db)):
    defect = db.query(Defect).filter(Defect.bug_id == bug_id.upper()).first()
    if not defect:
        raise HTTPException(status_code=404, detail=f"Defect {bug_id} not found")

    rel = db.query(Release).filter(Release.id == defect.release_id).first() if defect.release_id else None
    return {
        "id": defect.id,
        "bug_id": defect.bug_id,
        "title": defect.title,
        "severity": defect.severity,
        "priority": defect.priority,
        "module": defect.module,
        "environment": defect.environment,
        "steps_to_reproduce": defect.steps_to_reproduce,
        "expected_result": defect.expected_result,
        "actual_result": defect.actual_result,
        "root_cause": defect.root_cause,
        "status": defect.status,
        "release_version": rel.version if rel else "v2.4.0",
        "created_at": defect.created_at.isoformat() if defect.created_at else ""
    }

@router.post("", status_code=status.HTTP_201_CREATED, response_model=DefectResponse)
def create_defect(payload: DefectCreate, db: Session = Depends(get_db)):
    count = db.query(Defect).count() + 101
    bug_code = f"BUG-{count}"

    evidence_str = json.dumps(payload.evidence) if payload.evidence else None
    new_defect = Defect(
        bug_id=bug_code,
        title=payload.title,
        severity=payload.severity.upper(),
        priority=payload.priority.upper(),
        module=payload.module.upper(),
        environment=payload.environment or "STAGING",
        steps_to_reproduce=payload.steps_to_reproduce,
        expected_result=payload.expected_result,
        actual_result=payload.actual_result,
        evidence_json=evidence_str,
        root_cause=payload.root_cause or "",
        status="OPEN",
        release_id=payload.release_id
    )
    db.add(new_defect)
    db.commit()
    db.refresh(new_defect)

    rel = db.query(Release).filter(Release.id == payload.release_id).first() if payload.release_id else None
    return {
        "id": new_defect.id,
        "bug_id": new_defect.bug_id,
        "title": new_defect.title,
        "severity": new_defect.severity,
        "priority": new_defect.priority,
        "module": new_defect.module,
        "environment": new_defect.environment,
        "steps_to_reproduce": new_defect.steps_to_reproduce,
        "expected_result": new_defect.expected_result,
        "actual_result": new_defect.actual_result,
        "root_cause": new_defect.root_cause,
        "status": new_defect.status,
        "release_version": rel.version if rel else "v2.4.0",
        "created_at": new_defect.created_at.isoformat()
    }

@router.put("/{bug_id}", response_model=DefectResponse)
def update_defect(bug_id: str, payload: DefectUpdate, db: Session = Depends(get_db)):
    defect = db.query(Defect).filter(Defect.bug_id == bug_id.upper()).first()
    if not defect:
        raise HTTPException(status_code=404, detail=f"Defect {bug_id} not found")

    if payload.title:
        defect.title = payload.title
    if payload.severity:
        defect.severity = payload.severity.upper()
    if payload.priority:
        defect.priority = payload.priority.upper()
    if payload.status:
        defect.status = payload.status.upper()
    if payload.root_cause:
        defect.root_cause = payload.root_cause

    db.commit()
    db.refresh(defect)

    rel = db.query(Release).filter(Release.id == defect.release_id).first() if defect.release_id else None
    return {
        "id": defect.id,
        "bug_id": defect.bug_id,
        "title": defect.title,
        "severity": defect.severity,
        "priority": defect.priority,
        "module": defect.module,
        "environment": defect.environment,
        "steps_to_reproduce": defect.steps_to_reproduce,
        "expected_result": defect.expected_result,
        "actual_result": defect.actual_result,
        "root_cause": defect.root_cause,
        "status": defect.status,
        "release_version": rel.version if rel else "v2.4.0",
        "created_at": defect.created_at.isoformat()
    }
