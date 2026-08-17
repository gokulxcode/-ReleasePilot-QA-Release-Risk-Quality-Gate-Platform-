import json
import uuid
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.models.models import TargetApplication, QAScan, QAFinding, Defect, Release
from backend.app.services.qa_scanner.url_validator import validate_url_security
from backend.app.services.qa_scanner.scanner import execute_full_target_qa_scan, call_gemini_summary

router = APIRouter(prefix="/releasepilot", tags=["ReleasePilot Target Applications & Black-Box Scanner"])

def utc_now():
    return datetime.now(timezone.utc)

# ----------------------------------------------------
# PYDANTIC SCHEMAS
# ----------------------------------------------------

class ValidateUrlRequest(BaseModel):
    url: str

class TargetCreateRequest(BaseModel):
    name: str
    url: str
    environment: Optional[str] = "STAGING"
    description: Optional[str] = ""
    auth_type: Optional[str] = "NONE"

class TargetResponse(BaseModel):
    id: int
    name: str
    url: str
    environment: str
    description: Optional[str]
    auth_type: str
    status: str
    last_scan_at: Optional[str]
    last_risk_score: int
    last_risk_level: str
    created_at: str

class CreateDefectFromFindingRequest(BaseModel):
    finding_id: int
    severity: Optional[str] = "HIGH"
    priority: Optional[str] = "HIGH"

# ----------------------------------------------------
# TARGET APPLICATION ENDPOINTS
# ----------------------------------------------------

@router.post("/targets/validate")
async def validate_target_url(payload: ValidateUrlRequest):
    """
    Validate target URL format, DNS resolution, and enforce strict SSRF protection rules.
    """
    validation_res = validate_url_security(payload.url)
    return validation_res

@router.get("/targets", response_model=List[TargetResponse])
def list_target_applications(db: Session = Depends(get_db)):
    """
    List all registered target applications with their latest scan risk metrics.
    """
    targets = db.query(TargetApplication).order_by(TargetApplication.created_at.desc()).all()
    results = []
    for t in targets:
        results.append(TargetResponse(
            id=t.id,
            name=t.name,
            url=t.url,
            environment=t.environment,
            description=t.description,
            auth_type=t.auth_type,
            status=t.status,
            last_scan_at=t.last_scan_at.isoformat() if t.last_scan_at else None,
            last_risk_score=t.last_risk_score or 0,
            last_risk_level=t.last_risk_level or "LOW",
            created_at=t.created_at.isoformat() if t.created_at else ""
        ))
    return results

@router.post("/targets", status_code=status.HTTP_201_CREATED, response_model=TargetResponse)
def create_target_application(payload: TargetCreateRequest, db: Session = Depends(get_db)):
    """
    Onboard a new web application target into ReleasePilot.
    """
    val = validate_url_security(payload.url)
    if not val["is_valid"]:
        raise HTTPException(
            status_code=400,
            detail=f"URL validation failed: {val.get('error')}"
        )

    new_target = TargetApplication(
        name=payload.name.strip(),
        url=val["normalized_url"],
        environment=payload.environment.upper() if payload.environment else "STAGING",
        description=payload.description.strip() if payload.description else "",
        auth_type=payload.auth_type.upper() if payload.auth_type else "NONE",
        status="ACTIVE",
        last_risk_score=0,
        last_risk_level="LOW"
    )
    db.add(new_target)
    db.commit()
    db.refresh(new_target)

    return TargetResponse(
        id=new_target.id,
        name=new_target.name,
        url=new_target.url,
        environment=new_target.environment,
        description=new_target.description,
        auth_type=new_target.auth_type,
        status=new_target.status,
        last_scan_at=None,
        last_risk_score=0,
        last_risk_level="LOW",
        created_at=new_target.created_at.isoformat()
    )

@router.get("/targets/{target_id}")
def get_target_details(target_id: int, db: Session = Depends(get_db)):
    """
    Get target application detail along with historical scans.
    """
    target = db.query(TargetApplication).filter(TargetApplication.id == target_id).first()
    if not target:
        raise HTTPException(status_code=404, detail=f"Target application {target_id} not found")

    scans = db.query(QAScan).filter(QAScan.target_id == target_id).order_by(QAScan.started_at.desc()).limit(10).all()
    scan_summaries = []
    for s in scans:
        scan_summaries.append({
            "id": s.id,
            "scan_code": s.scan_code,
            "started_at": s.started_at.isoformat() if s.started_at else "",
            "duration_ms": s.duration_ms,
            "status": s.status,
            "risk_score": s.risk_score,
            "risk_level": s.risk_level,
            "quality_gate_decision": s.quality_gate_decision,
            "total_checks": s.total_checks,
            "passed": s.passed_checks,
            "warnings": s.warning_checks,
            "failures": s.failed_checks,
            "critical": s.critical_checks
        })

    return {
        "id": target.id,
        "name": target.name,
        "url": target.url,
        "environment": target.environment,
        "description": target.description,
        "auth_type": target.auth_type,
        "status": target.status,
        "last_scan_at": target.last_scan_at.isoformat() if target.last_scan_at else None,
        "last_risk_score": target.last_risk_score,
        "last_risk_level": target.last_risk_level,
        "created_at": target.created_at.isoformat(),
        "recent_scans": scan_summaries
    }

@router.delete("/targets/{target_id}")
def delete_target_application(target_id: int, db: Session = Depends(get_db)):
    """
    Delete a target application and its associated scans.
    """
    target = db.query(TargetApplication).filter(TargetApplication.id == target_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="Target not found")
    
    db.delete(target)
    db.commit()
    return {"message": f"Target {target_id} deleted successfully."}

# ----------------------------------------------------
# BLACK-BOX SCAN EXECUTION ENDPOINTS
# ----------------------------------------------------

@router.post("/targets/{target_id}/scan")
async def trigger_target_scan(target_id: int, db: Session = Depends(get_db)):
    """
    Execute full automated black-box QA scan against target application.
    Executes availability, performance, JS console, network, link, resource, security, and accessibility checks.
    """
    target = db.query(TargetApplication).filter(TargetApplication.id == target_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="Target application not found")

    target.status = "SCANNING"
    db.commit()

    # Generate Unique Scan Code
    scan_count = db.query(QAScan).count() + 1001
    scan_code = f"SCAN-{scan_count}"

    new_scan = QAScan(
        target_id=target.id,
        scan_code=scan_code,
        started_at=utc_now(),
        status="RUNNING",
        risk_score=0,
        risk_level="LOW"
    )
    db.add(new_scan)
    db.commit()
    db.refresh(new_scan)

    # Run the end-to-end scanner
    scan_result = await execute_full_target_qa_scan(target.url, target.environment)

    risk_meta = scan_result.get("risk_assessment", {})
    counts = risk_meta.get("counts", {})

    new_scan.completed_at = utc_now()
    new_scan.duration_ms = scan_result.get("duration_ms", 0)
    new_scan.status = "COMPLETED" if scan_result.get("success") else "FAILED"
    new_scan.risk_score = risk_meta.get("risk_score", 0)
    new_scan.risk_level = risk_meta.get("risk_level", "LOW")
    new_scan.quality_gate_decision = risk_meta.get("gate_decision", "SAFE TO REVIEW")
    new_scan.total_checks = counts.get("total_checks", 0)
    new_scan.passed_checks = counts.get("passed", 0)
    new_scan.warning_checks = counts.get("warnings", 0)
    new_scan.failed_checks = counts.get("failures", 0)
    new_scan.critical_checks = counts.get("critical", 0)
    new_scan.ai_summary = scan_result.get("ai_summary")

    summary_payload = {
        "factors": risk_meta.get("factors", []),
        "recommendations": risk_meta.get("recommendations", []),
        "dom_analysis": scan_result.get("dom_analysis", {}),
        "browser_executed": scan_result.get("browser_executed", False),
        "status_code": scan_result.get("status_code", 0)
    }
    new_scan.summary_json = json.dumps(summary_payload)
    new_scan.suggested_tests_json = json.dumps(scan_result.get("discovered_test_cases", []))

    # Persist Individual Findings
    for f in scan_result.get("findings", []):
        finding_row = QAFinding(
            scan_id=new_scan.id,
            category=f.get("category", "AVAILABILITY"),
            severity=f.get("severity", "INFO"),
            title=f.get("title", "Check"),
            description=f.get("description", ""),
            evidence=f.get("evidence", ""),
            expected=f.get("expected", ""),
            actual=f.get("actual", ""),
            recommendation=f.get("recommendation", ""),
            status="OPEN"
        )
        db.add(finding_row)

    # Update Target Status
    target.status = "COMPLETED" if scan_result.get("success") else "FAILED"
    target.last_scan_at = new_scan.completed_at
    target.last_risk_score = new_scan.risk_score
    target.last_risk_level = new_scan.risk_level
    db.commit()

    return {
        "scan_id": new_scan.id,
        "scan_code": new_scan.scan_code,
        "target_id": target.id,
        "target_name": target.name,
        "target_url": target.url,
        "status": new_scan.status,
        "risk_score": new_scan.risk_score,
        "risk_level": new_scan.risk_level,
        "quality_gate_decision": new_scan.quality_gate_decision,
        "duration_ms": new_scan.duration_ms,
        "counts": counts,
        "findings_count": len(scan_result.get("findings", [])),
        "suggested_tests_count": len(scan_result.get("discovered_test_cases", []))
    }

@router.get("/scans/{scan_id}")
def get_scan_status(scan_id: int, db: Session = Depends(get_db)):
    """
    Get summary status of a specific QA scan.
    """
    scan = db.query(QAScan).filter(QAScan.id == scan_id).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")
    
    target = db.query(TargetApplication).filter(TargetApplication.id == scan.target_id).first()

    return {
        "id": scan.id,
        "scan_code": scan.scan_code,
        "target_id": scan.target_id,
        "target_name": target.name if target else "Unknown",
        "target_url": target.url if target else "",
        "status": scan.status,
        "started_at": scan.started_at.isoformat() if scan.started_at else "",
        "completed_at": scan.completed_at.isoformat() if scan.completed_at else None,
        "duration_ms": scan.duration_ms,
        "risk_score": scan.risk_score,
        "risk_level": scan.risk_level,
        "quality_gate_decision": scan.quality_gate_decision,
        "counts": {
            "total_checks": scan.total_checks,
            "passed": scan.passed_checks,
            "warnings": scan.warning_checks,
            "failures": scan.failed_checks,
            "critical": scan.critical_checks
        }
    }

@router.get("/scans/{scan_id}/results")
def get_scan_results(scan_id: int, db: Session = Depends(get_db)):
    """
    Get comprehensive scan report with all findings, discovered elements, test cases, and quality gate breakdown.
    """
    scan = db.query(QAScan).filter(QAScan.id == scan_id).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")

    target = db.query(TargetApplication).filter(TargetApplication.id == scan.target_id).first()
    findings = db.query(QAFinding).filter(QAFinding.scan_id == scan_id).order_by(QAFinding.id.asc()).all()

    findings_list = []
    for f in findings:
        findings_list.append({
            "id": f.id,
            "category": f.category,
            "severity": f.severity,
            "title": f.title,
            "description": f.description,
            "evidence": f.evidence,
            "expected": f.expected,
            "actual": f.actual,
            "recommendation": f.recommendation,
            "status": f.status,
            "defect_id": f.defect_id
        })

    summary_data = json.loads(scan.summary_json) if scan.summary_json else {}
    suggested_tests = json.loads(scan.suggested_tests_json) if scan.suggested_tests_json else []

    return {
        "scan_id": scan.id,
        "scan_code": scan.scan_code,
        "target": {
            "id": target.id if target else 0,
            "name": target.name if target else "Unknown",
            "url": target.url if target else "",
            "environment": target.environment if target else "STAGING"
        },
        "started_at": scan.started_at.isoformat() if scan.started_at else "",
        "completed_at": scan.completed_at.isoformat() if scan.completed_at else None,
        "duration_ms": scan.duration_ms,
        "status": scan.status,
        "risk_score": scan.risk_score,
        "risk_level": scan.risk_level,
        "quality_gate_decision": scan.quality_gate_decision,
        "ai_summary": scan.ai_summary,
        "counts": {
            "total_checks": scan.total_checks,
            "passed": scan.passed_checks,
            "warnings": scan.warning_checks,
            "failures": scan.failed_checks,
            "critical": scan.critical_checks
        },
        "factors": summary_data.get("factors", []),
        "recommendations": summary_data.get("recommendations", []),
        "dom_analysis": summary_data.get("dom_analysis", {}),
        "browser_executed": summary_data.get("browser_executed", False),
        "status_code": summary_data.get("status_code", 200),
        "findings": findings_list,
        "suggested_tests": suggested_tests
    }

# ----------------------------------------------------
# DEFECT CREATION FROM SCAN FINDING
# ----------------------------------------------------

@router.post("/scans/{scan_id}/create-defect")
def create_defect_from_finding(
    scan_id: int,
    payload: CreateDefectFromFindingRequest,
    db: Session = Depends(get_db)
):
    """
    Seamlessly convert a black-box scan finding into a first-class ReleasePilot Defect with BUG-xxx ID.
    """
    scan = db.query(QAScan).filter(QAScan.id == scan_id).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")

    target = db.query(TargetApplication).filter(TargetApplication.id == scan.target_id).first()
    finding = db.query(QAFinding).filter(QAFinding.id == payload.finding_id, QAFinding.scan_id == scan_id).first()
    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found for this scan")

    # Generate bug code
    bug_count = db.query(Defect).count() + 101
    bug_code = f"BUG-{bug_count}"

    steps_text = (
        f"1. Navigate to target application at '{target.url if target else 'N/A'}'\n"
        f"2. Execute black-box automated check '{finding.title}'\n"
        f"3. Category: {finding.category}\n"
        f"4. Evidence observed: {finding.evidence or 'N/A'}"
    )

    evidence_dict = {
        "scan_code": scan.scan_code,
        "target_url": target.url if target else "",
        "category": finding.category,
        "evidence": finding.evidence,
        "recommendation": finding.recommendation,
        "note": "External target — internal server-side trace unavailable."
    }

    new_defect = Defect(
        bug_id=bug_code,
        title=f"[{finding.category}] {finding.title}",
        severity=payload.severity.upper() if payload.severity else (finding.severity.upper() if finding.severity in ["LOW", "MEDIUM", "HIGH", "CRITICAL"] else "HIGH"),
        priority=payload.priority.upper() if payload.priority else "HIGH",
        module=f"TARGET-{finding.category}",
        environment=target.environment if target else "STAGING",
        steps_to_reproduce=steps_text,
        expected_result=finding.expected or "Operational standard behavior",
        actual_result=finding.actual or finding.description or "Automated check failure",
        evidence_json=json.dumps(evidence_dict),
        root_cause=f"Black-Box Finding: {finding.recommendation or 'Remediate according to finding details.'}",
        status="OPEN",
        release_id=2 # Link to active staging release context
    )

    db.add(new_defect)
    finding.status = "CONVERTED_TO_DEFECT"
    finding.defect_id = bug_code
    db.commit()
    db.refresh(new_defect)

    return {
        "success": True,
        "bug_id": new_defect.bug_id,
        "defect_id": new_defect.id,
        "title": new_defect.title,
        "severity": new_defect.severity,
        "status": new_defect.status,
        "finding_id": finding.id
    }

# ----------------------------------------------------
# REPORT EXPORT ENDPOINT
# ----------------------------------------------------

@router.get("/scans/{scan_id}/report")
def export_scan_qa_report(scan_id: int, db: Session = Depends(get_db)):
    """
    Generate clean, printable QA Release Audit Report for stakeholders.
    """
    scan = db.query(QAScan).filter(QAScan.id == scan_id).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")

    target = db.query(TargetApplication).filter(TargetApplication.id == scan.target_id).first()
    findings = db.query(QAFinding).filter(QAFinding.scan_id == scan_id).all()
    summary_data = json.loads(scan.summary_json) if scan.summary_json else {}

    return {
        "report_type": "RELEASEPILOT_BLACKBOX_QA_AUDIT",
        "generated_at": utc_now().isoformat(),
        "scan_code": scan.scan_code,
        "target": {
            "name": target.name if target else "",
            "url": target.url if target else "",
            "environment": target.environment if target else "STAGING"
        },
        "executive_summary": {
            "risk_score": scan.risk_score,
            "risk_level": scan.risk_level,
            "quality_gate_decision": scan.quality_gate_decision,
            "ai_synthesis": scan.ai_summary or "Deterministic analysis completed."
        },
        "check_metrics": {
            "total_checks": scan.total_checks,
            "passed": scan.passed_checks,
            "warnings": scan.warning_checks,
            "failures": scan.failed_checks,
            "critical": scan.critical_checks
        },
        "factors": summary_data.get("factors", []),
        "recommendations": summary_data.get("recommendations", []),
        "findings_count": len(findings),
        "critical_and_high_findings": [
            {
                "title": f.title,
                "category": f.category,
                "severity": f.severity,
                "evidence": f.evidence,
                "recommendation": f.recommendation
            }
            for f in findings if f.severity in ("HIGH", "CRITICAL")
        ]
    }
