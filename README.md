# ReleasePilot — Intelligent QA Release Risk & Autonomous Quality Gate Platform

[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?style=flat-square&logo=fastapi)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/Frontend-React%2018%20%2B%20TypeScript-61DAFB?style=flat-square&logo=react)](https://reactjs.org)
[![Tailwind CSS](https://img.shields.io/badge/Styling-Tailwind%20CSS-38B2AC?style=flat-square&logo=tailwind-css)](https://tailwindcss.com)
[![Pytest](https://img.shields.io/badge/Testing-Pytest%20(105%20Tests%20Passed)-0A9EDC?style=flat-square&logo=pytest)](https://pytest.org)
[![Playwright](https://img.shields.io/badge/Automation-Playwright-2EAD33?style=flat-square&logo=playwright)](https://playwright.dev)
[![Quality Gate](https://img.shields.io/badge/Quality%20Gate-Autonomous%20SHIP%2FBLOCK-emerald?style=flat-square)](https://github.com)

---

## 1. Project Overview & Problem Statement

Traditional software release validation typically relies on binary pass/fail unit and regression testing. While individual test suites confirm isolated logic, they often fail to answer the broader engineering question:

> **"Given all changes in this release, downstream API impacts, permission boundaries, and SLA performance, is this software build truly SAFE TO SHIP or should it be BLOCKED?"**

**ReleasePilot** is an enterprise-grade Quality Assurance engineering platform that bridges developer releases with evidence-based quality decisions. It analyzes code changes, maps affected workflows, selects and executes relevant automated tests, validates APIs and RBAC boundaries, injects controlled failures in a Chaos Lab, traces errors end-to-end across full-stack boundaries, calculates deterministic risk scores, and autonomously enforces **SHIP / BLOCK** release quality gates.

---

## 2. Dual-Target QA Paradigm: Controlled vs. Black-Box

ReleasePilot evaluates both **controlled enterprise applications** and **external web applications**:

```
                               ReleasePilot QA Platform
                                          │
                  ┌───────────────────────┴───────────────────────┐
                  ▼                                               ▼
         Controlled Target                               External Targets
        (WorkHub Collaboration)                         (Any Public URL)
  ─────────────────────────────────               ─────────────────────────────────
  • Full-Stack Visibility                         • Black-Box Automated Discovery
  • REST API & SQLite/MySQL Database              • URL Validation & SSRF Guard
  • Request Tracing (REQ-YYYY-XXXXXX)             • HTTP Availability & Latency
  • Multi-Role RBAC (Admin/Mgr/Emp)               • SSL/TLS Certificate Audit
  • Chaos Failure Lab (8 Injection Modes)         • DOM Parsing & Heading Hierarchy
  • Full-Stack Root Cause Analysis (RCA)          • Browser Automation & Console Errors
  • Regression Diff & Golden Baseline             • Broken Links & Resource Sentinel
  • First-Class Defect Lifecycle                  • Security Headers & Basic A11y
                                                  • Auto-Discovered Test Cases
```

---

## 3. High-Level System Architecture

```
+-----------------------------------------------------------------------------------+
|                              REACT + TS FRONTEND                                 |
|  +-------------------------------------+  +------------------------------------+  |
|  |     WorkHub Enterprise App          |  |     ReleasePilot QA Cockpit        |  |
|  |  • Login & RBAC UI                  |  |  • Overview & QA Test Pyramid      |  |
|  |  • Projects & Tasks Kanban/List     |  |  • Target Applications (URL Scan)  |  |
|  |  • Search & Notifications           |  |  • Releases & Change Impact        |  |
|  |  • Cart & Mock Payment Checkout     |  |  • 75+ Test Suite Runner (API/UI)  |  |
|  |  • Admin User Management            |  |  • Chaos Failure Injection Lab     |  |
|  |  +----------------------------------+  |  • Contract & RBAC Matrix Checker  |  |
|  |                                        |  |  • Full-Stack RCA & Trace REQ-xxx  |  |
|  |                                        |  |  • Quality Gate (SHIP / BLOCK)  |  |
|  |                                        |  |  • 12-Step Guided Interview Demo|  |
|  +-------------------------------------+  +------------------------------------+  |
+-----------------------------------------------------------------------------------+
                                         │ REST APIs & Black-Box Scanner
                                         ▼
+-----------------------------------------------------------------------------------+
|                               FASTAPI BACKEND                                     |
|  +-----------------------------------------------------------------------------+  |
|  | Middlewares: Request Correlation ID (REQ-xxx) | Chaos Injection Interceptor |  |
|  +-----------------------------------------------------------------------------+  |
|  +-----------------------------+  +--------------------------------------------+  |
|  | WorkHub REST Services       |  | ReleasePilot QA Engines                    |  |
|  | • /api/auth (JWT, Roles)    |  | • Black-Box QA Scanner Engine (SSRF Guard) |  |
|  | • /api/projects & /api/tasks|  | • Change Impact Analyzer                   |  |
|  | • /api/comments & /api/notifs|  | • Deterministic Risk Scoring Engine        |  |
|  | • /api/search (Latency test)|  | • Live Test Runner (Pytest & Playwright)  |  |
|  | • /api/cart & /api/payments |  | • API Contract Validator (Schema diff)    |  |
|  | • /api/admin/users          |  | • Root Cause Analyzer (Deterministic + AI)|  |
|  | +---------------------------+  | • Autonomous Quality Gate Evaluator        |  |
|  +-----------------------------+  +--------------------------------------------+  |
+-----------------------------------------------------------------------------------+
                                         │
                                         ▼
+-----------------------------------------------------------------------------------+
|                        DATABASE & PERSISTENCE (SQLite/MySQL)                      |
| • users, roles, projects, tasks, comments, notifications, payments, audit_logs     |
| • releases, test_cases, test_runs, test_results, defects, traces, chaos_states     |
| • target_applications, qa_scans, qa_findings                                      |
+-----------------------------------------------------------------------------------+
```

---

## 4. Target Application & Black-Box QA Scanner

### Key Scanning Capabilities

1. **SSRF & Security Policy Enforcement**:
   - Enforces strict schema rules (`http://` and `https://` only).
   - Validates hostname syntax and executes DNS resolution.
   - Rejects loopback (`127.0.0.0/8`, `::1`), private ranges (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`), and link-local/cloud metadata addresses (`169.254.0.0/16`).
   - Rejects non-HTTP protocols (`file://`, `ftp://`, `gopher://`).
2. **HTTP Availability & SLA Latency**:
   - Measures status code (200, 3xx, 4xx, 5xx), Time to First Byte (TTFB), and follows safe redirect chains.
3. **SSL/TLS Certificate Audit**:
   - Inspects certificate validity, cipher suite, subject, issuer, and expiration date.
4. **DOM Structure & Basic Accessibility**:
   - Analyzes page title, viewport responsiveness meta tag, H1 heading hierarchy.
   - Evaluates basic accessibility signals (missing image `alt` attributes, unlabeled form inputs, missing root `<html>` `lang` attribute).
5. **Same-Domain Link Integrity**:
   - Discovers internal links and probes them up to a safe cap (max 25) to catch broken 404/5xx internal routes.
6. **Static Resource Audit**:
   - Discovers referenced images, CSS stylesheets, and JavaScript files to flag broken static assets.
7. **Headless Browser Dynamic Execution**:
   - Uses Playwright to execute headless Chromium, measuring DOM readiness and capturing runtime JavaScript console errors & failed client-side network calls.
8. **Automated Test Case Discovery**:
   - Generates suggested QA scenarios (`TC-AUTO-001`, `TC-AUTO-002`, etc.) based on discovered forms, inputs, buttons, and navigation elements.
9. **Deterministic Target Risk Score (0-100)**:
   - Evaluates 7 weighted factors: Availability (25%), Performance (15%), Browser (20%), Network (15%), Resources (10%), Security (10%), Accessibility (5%).
   - Quality Gate Verdict: **SAFE TO REVIEW**, **CONDITIONAL**, or **BLOCK**.
10. **Defect Creation & Report Export**:
    - Converts any scan finding into a first-class ReleasePilot Defect with a unique `BUG-xxx` ID.
    - Generates a clean, exportable QA Release Audit Report.

---

## 5. Demo Credentials (WorkHub Target)

| Role | Email | Password | Permissions |
| :--- | :--- | :--- | :--- |
| **ADMIN** | `admin@workhub.com` | `admin123` | Full access to all projects, tasks, and administrative directory |
| **MANAGER** | `manager@workhub.com` | `manager123` | Create/edit projects, manage tasks, access team data |
| **EMPLOYEE** | `employee@workhub.com` | `employee123` | Access assigned tasks, add comments, view own profile |

---

## 6. Live Interview Demonstration Scenarios

### Scenario 1: RBAC Permission Boundary Leak (Security Regression)
1. In the **Failure Lab**, activate `Simulate RBAC Permission Leak`.
2. Go to **Permission Tests** or log in as Employee in WorkHub and access `/api/admin/users`.
3. Backend returns `HTTP 200 OK` instead of expected `HTTP 403 Forbidden`.
4. ReleasePilot flags **CRITICAL SECURITY REGRESSION**, links trace `REQ-2026-000182`, and the Release Gate transitions to **RELEASE BLOCKED**.

### Scenario 2: Search Latency Regression (+1566% SLA Breach)
1. In the **Failure Lab**, toggle `Simulate Search Service Latency`.
2. Execute a search in WorkHub: response latency jumps from 300ms to 5020ms.
3. ReleasePilot captures trace `REQ-2026-000183`, identifies missing DB index, and flags high release risk.

### Scenario 3: API Contract Mutation (Breaking Schema Change)
1. In the **Failure Lab**, activate `Simulate API Schema Contract Mismatch`.
2. Navigate to **API Monitor & Contracts**.
3. Schema validator detects breaking change (`userId` renamed to `id`).

### Scenario 4: Shopping Cart Arithmetic Defect
1. In the **Failure Lab**, toggle `Simulate Cart Calculation Rounding Defect`.
2. Add items to cart ($100 + $200 + $300): backend outputs $700 instead of $600.
3. Test suite catches mathematical discrepancy with detailed failure assert diff.

### Scenario 5: External Target URL Black-Box Scanning
1. Navigate to **Target Applications (URL Scan)**.
2. Enter a public URL (e.g. `https://example.com`) and click **Validate URL**.
3. Observe instant SSRF policy check, DNS resolution, and reachability indicator.
4. Click **Start QA Scan** and watch real-time sequential check execution across 11 stages.
5. Review the deterministic risk score (e.g. 24/100, LOW RISK), Quality Gate decision (**SAFE TO REVIEW**), multi-factor weights, DOM inventory, and auto-discovered test cases.
6. Click **Create Defect** on any finding to file a tracked bug into ReleasePilot's defect database.

---

## 7. How to Run Locally

### Terminal 1: Backend Server (FastAPI)
```bash
# From repository root:
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```
- API Swagger Docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- Health Check: [http://127.0.0.1:8000/api/health](http://127.0.0.1:8000/api/health)

### Terminal 2: Frontend Dev Server (React + Vite)
```bash
cd frontend
npm run dev
```
- Web Application: [http://localhost:3000](http://localhost:3000)

### Running Automated Test Suite
```bash
# Run all 105 automated unit, regression, and target scanner tests:
pytest backend/tests/ -v
```
