import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.core.config import settings
from backend.app.models.models import TestCase

router = APIRouter(prefix="/test-cases", tags=["ReleasePilot Test Cases"])

class TestCaseCreate(BaseModel):
    test_id: str
    title: str
    module: str
    preconditions: Optional[str] = ""
    steps: str
    expected_result: str
    priority: Optional[str] = "HIGH"
    test_type: Optional[str] = "FUNCTIONAL"
    automation_status: Optional[str] = "AUTOMATED"
    tags: Optional[str] = "core"

class TestCaseResponse(BaseModel):
    id: int
    test_id: str
    title: str
    module: str
    preconditions: Optional[str]
    steps: str
    expected_result: str
    priority: str
    test_type: str
    automation_status: str
    tags: str
    created_at: str

class GenerateTestCasesRequest(BaseModel):
    requirement_text: str
    module_name: Optional[str] = "GENERAL"

class GeneratedTestCaseItem(BaseModel):
    test_id: str
    title: str
    test_type: str
    priority: str
    preconditions: str
    steps: str
    expected_result: str

class GenerateTestCasesResponse(BaseModel):
    requirement: str
    generated_by: str # "GEMINI_AI" or "RULE_BASED_FALLBACK"
    count: int
    test_cases: List[GeneratedTestCaseItem]

@router.get("", response_model=List[TestCaseResponse])
def get_test_cases(
    module: Optional[str] = None,
    test_type: Optional[str] = None,
    priority: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(TestCase)
    if module:
        query = query.filter(TestCase.module == module.upper())
    if test_type:
        query = query.filter(TestCase.test_type == test_type.upper())
    if priority:
        query = query.filter(TestCase.priority == priority.upper())
    
    test_cases = query.order_by(TestCase.test_id.asc()).all()
    return [
        {
            "id": tc.id,
            "test_id": tc.test_id,
            "title": tc.title,
            "module": tc.module,
            "preconditions": tc.preconditions or "",
            "steps": tc.steps,
            "expected_result": tc.expected_result,
            "priority": tc.priority,
            "test_type": tc.test_type,
            "automation_status": tc.automation_status,
            "tags": tc.tags or "",
            "created_at": tc.created_at.isoformat() if tc.created_at else ""
        }
        for tc in test_cases
    ]

@router.post("", status_code=status.HTTP_201_CREATED, response_model=TestCaseResponse)
def create_test_case(payload: TestCaseCreate, db: Session = Depends(get_db)):
    existing = db.query(TestCase).filter(TestCase.test_id == payload.test_id).first()
    if existing:
        raise HTTPException(status_code=400, detail=f"Test case with ID {payload.test_id} already exists")

    tc = TestCase(
        test_id=payload.test_id,
        title=payload.title,
        module=payload.module.upper(),
        preconditions=payload.preconditions or "",
        steps=payload.steps,
        expected_result=payload.expected_result,
        priority=payload.priority.upper() if payload.priority else "HIGH",
        test_type=payload.test_type.upper() if payload.test_type else "FUNCTIONAL",
        automation_status=payload.automation_status or "AUTOMATED",
        tags=payload.tags or "core"
    )
    db.add(tc)
    db.commit()
    db.refresh(tc)

    return {
        "id": tc.id,
        "test_id": tc.test_id,
        "title": tc.title,
        "module": tc.module,
        "preconditions": tc.preconditions,
        "steps": tc.steps,
        "expected_result": tc.expected_result,
        "priority": tc.priority,
        "test_type": tc.test_type,
        "automation_status": tc.automation_status,
        "tags": tc.tags,
        "created_at": tc.created_at.isoformat()
    }

@router.post("/generate", response_model=GenerateTestCasesResponse)
def generate_test_cases_ai(payload: GenerateTestCasesRequest):
    req_text = payload.requirement_text.strip()
    generated_items = []
    generated_by = "RULE_BASED_FALLBACK"

    # Optional Gemini Integration
    if settings.GEMINI_API_KEY:
        try:
            import google.generativeai as genai
            genai.configure(api_key=settings.GEMINI_API_KEY)
            model = genai.GenerativeModel("gemini-3.7-flash")
            prompt = f"""
You are a senior QA Test Engineer. Generate 10 comprehensive QA test scenarios for this requirement:
"{req_text}"

Return ONLY a JSON array with objects formatted as:
[
  {{
    "test_id": "TC-GEN-001",
    "title": "Title",
    "test_type": "FUNCTIONAL|SECURITY|API|PERFORMANCE|UI|BOUNDARY|NEGATIVE",
    "priority": "CRITICAL|HIGH|MEDIUM|LOW",
    "preconditions": "...",
    "steps": "1. ...\\n2. ...",
    "expected_result": "..."
  }}
]
"""
            ai_res = model.generate_content(prompt)
            text_res = ai_res.text.strip()
            if "```json" in text_res:
                text_res = text_res.split("```json")[1].split("```")[0].strip()
            elif "```" in text_res:
                text_res = text_res.split("```")[1].split("```")[0].strip()
            parsed = json.loads(text_res)
            if isinstance(parsed, list) and len(parsed) > 0:
                generated_items = [GeneratedTestCaseItem(**item) for item in parsed]
                generated_by = "GEMINI_AI"
        except Exception:
            # Fall back smoothly to deterministic QA engine
            pass

    # Deterministic Rule-Based Fallback if Gemini not available or failed
    if not generated_items:
        prefix = payload.module_name[:4].upper() if payload.module_name else "GEN"
        base_cases = [
            ("Happy Path Positive Verification", "FUNCTIONAL", "HIGH", "Authenticated user with valid permissions", f"1. Submit valid payload for '{req_text}'\n2. Verify API response HTTP 200/201\n3. Verify DB record created", "Operation succeeds and returns created entity with HTTP 201"),
            ("Empty Mandatory Fields Validation", "NEGATIVE", "HIGH", "Authenticated user", f"1. Submit empty/null payload for '{req_text}'\n2. Inspect response error code", "HTTP 400 Bad Request returned with descriptive field validation error"),
            ("Maximum Field Length Boundary Test", "BOUNDARY", "MEDIUM", "Authenticated user", f"1. Send maximum payload (>2000 chars) for '{req_text}'\n2. Verify handling", "HTTP 400 validation rejection or clean truncation without server crash"),
            ("Invalid Foreign Key Reference", "API", "HIGH", "Database running", f"1. Submit reference to non-existent ID (e.g. project_id=99999)\n2. Inspect response", "HTTP 400/404 returned cleanly, no uncaught 500 DB constraint crash"),
            ("Unauthorized User Role Access", "SECURITY", "CRITICAL", "User logged in with EMPLOYEE role", f"1. Call protected endpoint with unauthorized token\n2. Verify RBAC enforcement", "HTTP 403 Forbidden returned, request logged in security audit"),
            ("Missing Authentication Bearer Token", "SECURITY", "CRITICAL", "No active session", f"1. Send API request with missing Authorization header\n2. Check response", "HTTP 401 Unauthorized returned with 'MISSING_TOKEN' error code"),
            ("Duplicate Submission Idempotency", "INTEGRATION", "HIGH", "Authenticated user", f"1. Send duplicate request with identical idempotency token\n2. Verify single record created", "Only one record created, second response returns existing state"),
            ("Special Characters & SQL Injection Vector", "SECURITY", "HIGH", "Security test runner", f"1. Inject test payload: \"'; DROP TABLE users; -- <script>alert(1)</script>\"\n2. Verify sanitization", "Special characters safely escaped/parameterized, HTTP 400 or safe insert"),
            ("Upstream Service Timeout / Slow Network", "PERFORMANCE", "MEDIUM", "Chaos proxy enabled", f"1. Inject 5000ms upstream latency\n2. Verify client timeout and fallback handling", "Graceful timeout handling within SLA without UI freeze"),
            ("Concurrent Creation Race Condition", "CONCURRENCY", "MEDIUM", "Multi-threaded test client", f"1. Dispatch 10 parallel requests for '{req_text}' simultaneously\n2. Check DB consistency", "Thread-safe transaction handling with zero data corruption")
        ]

        for idx, (title, ttype, prio, pre, steps, exp) in enumerate(base_cases, 1):
            generated_items.append(GeneratedTestCaseItem(
                test_id=f"TC-{prefix}-{idx:03d}",
                title=f"{title} - {req_text[:40]}",
                test_type=ttype,
                priority=prio,
                preconditions=pre,
                steps=steps,
                expected_result=exp
            ))

    return {
        "requirement": req_text,
        "generated_by": generated_by,
        "count": len(generated_items),
        "test_cases": generated_items
    }
