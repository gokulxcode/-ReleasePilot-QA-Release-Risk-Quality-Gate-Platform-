export type UserRole = 'ADMIN' | 'MANAGER' | 'EMPLOYEE';

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: UserRole;
  department: string;
  is_active: boolean;
  created_at?: string;
}

export interface Project {
  id: number;
  name: string;
  description: string;
  owner_id: number;
  owner_name: string;
  status: 'ACTIVE' | 'PLANNING' | 'COMPLETED' | 'ARCHIVED';
  created_at: string;
}

export interface Task {
  id: number;
  title: string;
  description: string;
  project_id: number;
  project_name: string;
  assigned_to_id?: number;
  assigned_to_name?: string;
  priority: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  status: 'TODO' | 'IN_PROGRESS' | 'DONE';
  created_at: string;
  updated_at: string;
}

export interface Comment {
  id: number;
  task_id: number;
  author_id: number;
  author_name: string;
  content: string;
  created_at: string;
}

export interface Notification {
  id: number;
  title: string;
  message: string;
  is_read: boolean;
  type: string;
  created_at: string;
}

export interface Release {
  id: number;
  version: string;
  release_date: string;
  environment: string;
  changed_components: string[];
  commit_summary?: string;
  test_status: string;
  risk_score: number;
  decision: string;
  created_at: string;
}

export interface TestCase {
  id: number;
  test_id: string;
  title: string;
  module: string;
  preconditions?: string;
  steps: string;
  expected_result: string;
  priority: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  test_type: string;
  automation_status: string;
  tags?: string;
  created_at: string;
}

export interface TestResultDetail {
  test_id: string;
  title: string;
  module: string;
  test_type: string;
  status: 'PASS' | 'FAIL' | 'BLOCKED' | 'SKIPPED';
  duration_ms: number;
  status_code?: number;
  error_message?: string;
  request_id?: string;
}

export interface TestRunSummary {
  run_id: string;
  release_id: number;
  release_version: string;
  status: string;
  total_tests: number;
  passed: number;
  failed: number;
  blocked: number;
  skipped: number;
  duration_ms: number;
  started_at: string;
  completed_at: string;
  results: TestResultDetail[];
  risk_assessment: any;
}

export interface Defect {
  id: number;
  bug_id: string;
  title: string;
  severity: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  priority: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  module: string;
  environment: string;
  steps_to_reproduce: string;
  expected_result: string;
  actual_result: string;
  root_cause?: string;
  status: 'OPEN' | 'IN_PROGRESS' | 'FIXED' | 'RETEST' | 'CLOSED' | 'REOPENED';
  release_version?: string;
  created_at: string;
}

export interface ChaosFailureItem {
  key: string;
  name: string;
  description: string;
  is_active: boolean;
  affected_endpoint: string;
  category: string;
}

export interface RcaTraceStep {
  layer: string;
  timestamp: string;
  component: string;
  status: 'SUCCESS' | 'FAILURE' | 'WARNING' | 'INFO';
  detail: string;
  payload_snippet?: string;
}

export interface RcaReport {
  request_id: string;
  scenario_title: string;
  affected_module: string;
  failure_category: string;
  confidence_score: number;
  likely_root_cause: string;
  deterministic_evidence: string;
  suggested_fix: string;
  ai_insights?: string;
  timeline_trace: RcaTraceStep[];
}

export interface GateRuleAudit {
  rule_name: string;
  category: string;
  threshold: string;
  actual_value: string;
  passed: boolean;
  is_blocking: boolean;
  explanation: string;
}

export interface QualityGateEvaluation {
  release_id: number;
  release_version: string;
  decision: string;
  risk_score: number;
  risk_level: string;
  critical_failures_count: number;
  regression_failures_count: number;
  security_failures_count: number;
  api_contract_failures_count: number;
  primary_risk: string;
  affected_components: string[];
  blocking_reasons: string[];
  rule_audits: GateRuleAudit[];
  evaluated_at: string;
}

export interface TraceSummary {
  request_id: string;
  timestamp: string;
  service: string;
  endpoint: string;
  method: string;
  status_code: number;
  duration_ms: number;
  client_ip?: string;
  has_error: boolean;
}

export interface LogEntry {
  id: string;
  timestamp: string;
  level: 'INFO' | 'DEBUG' | 'WARN' | 'ERROR' | 'CRITICAL';
  service: string;
  endpoint: string;
  method: string;
  status_code: number;
  request_id: string;
  message: string;
}

// ----------------------------------------------------
// TARGET APPLICATIONS & BLACK-BOX QA SCANNER TYPES
// ----------------------------------------------------

export interface TargetApplication {
  id: number;
  name: string;
  url: string;
  environment: 'STAGING' | 'PRODUCTION' | 'DEV' | 'QA';
  description?: string;
  auth_type: string;
  status: 'ACTIVE' | 'UNREACHABLE' | 'SCANNING' | 'COMPLETED' | 'FAILED';
  last_scan_at?: string;
  last_risk_score: number;
  last_risk_level: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  created_at: string;
}

export interface QAFindingItem {
  id: number;
  category: 'AVAILABILITY' | 'PERFORMANCE' | 'BROWSER_ERRORS' | 'NETWORK' | 'BROKEN_LINKS' | 'RESOURCES' | 'SECURITY_HEADERS' | 'ACCESSIBILITY' | 'PAGE_STRUCTURE';
  severity: 'PASS' | 'INFO' | 'WARNING' | 'HIGH' | 'CRITICAL';
  title: string;
  description: string;
  evidence: string;
  expected: string;
  actual: string;
  recommendation: string;
  status: 'OPEN' | 'RESOLVED' | 'CONVERTED_TO_DEFECT';
  defect_id?: string;
}

export interface DiscoveredTestCaseItem {
  test_id: string;
  title: string;
  module: string;
  test_type: string;
  priority: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  preconditions: string;
  steps: string;
  expected_result: string;
  tags: string;
}

export interface DiscoveredElementsSummary {
  page_title?: string;
  element_counts: {
    links?: number;
    buttons?: number;
    forms?: number;
    inputs?: number;
    images?: number;
    h1_headings?: number;
    h2_headings?: number;
  };
  forms_count?: number;
}

export interface ScanRiskFactor {
  name: string;
  weight: number;
  score: number;
  description: string;
  status: 'NORMAL' | 'WARNING' | 'CRITICAL';
}

export interface QAScanDetail {
  scan_id: number;
  scan_code: string;
  target: {
    id: number;
    name: string;
    url: string;
    environment: string;
  };
  started_at: string;
  completed_at?: string;
  duration_ms: number;
  status: 'RUNNING' | 'COMPLETED' | 'FAILED' | 'CANCELLED';
  risk_score: number;
  risk_level: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  quality_gate_decision: 'SAFE TO REVIEW' | 'SHIP' | 'CONDITIONAL' | 'BLOCK';
  ai_summary?: string;
  counts: {
    total_checks: number;
    passed: number;
    warnings: number;
    failures: number;
    critical: number;
  };
  factors: ScanRiskFactor[];
  recommendations: string[];
  dom_analysis: DiscoveredElementsSummary;
  browser_executed: boolean;
  status_code: number;
  findings: QAFindingItem[];
  suggested_tests: DiscoveredTestCaseItem[];
}

export interface TargetValidationResult {
  is_valid: boolean;
  error?: string;
  normalized_url?: string;
  scheme?: string;
  hostname?: string;
  port?: number;
  path?: string;
  primary_ip?: string;
  resolved_ips?: string[];
  security_blocked?: boolean;
}
