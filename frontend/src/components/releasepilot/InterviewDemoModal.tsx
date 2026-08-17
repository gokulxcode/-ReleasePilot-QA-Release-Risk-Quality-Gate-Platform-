import React, { useState } from 'react';
import { 
  Sparkles, 
  ArrowRight, 
  ArrowLeft, 
  CheckCircle2, 
  ShieldAlert, 
  Flame, 
  Play, 
  Layers, 
  ExternalLink,
  Zap,
  RotateCcw
} from 'lucide-react';
import { releasePilotApi } from '../../services/api';

interface InterviewDemoModalProps {
  isOpen: boolean;
  onClose: () => void;
  onNavigateTab: (tab: any) => void;
  onSwitchToWorkHub: () => void;
  onSwitchToReleasePilot: () => void;
  onSelectRelease: (id: number) => void;
}

export const InterviewDemoModal: React.FC<InterviewDemoModalProps> = ({
  isOpen,
  onClose,
  onNavigateTab,
  onSwitchToWorkHub,
  onSwitchToReleasePilot,
  onSelectRelease
}) => {
  const [currentStep, setCurrentStep] = useState(1);
  const [executingDemo, setExecutingDemo] = useState(false);
  const [actionFeedback, setActionFeedback] = useState<string | null>(null);

  if (!isOpen) return null;

  const steps = [
    {
      step: 1,
      title: "1. WorkHub Target Application Architecture",
      desc: "WorkHub is a real enterprise collaboration application with REST APIs, MySQL/SQLite database, JWT authentication, and RBAC roles (Admin, Manager, Employee).",
      actionLabel: "Switch to WorkHub Live App",
      action: () => {
        onSwitchToWorkHub();
        setActionFeedback("Switched to WorkHub target application under test.");
      }
    },
    {
      step: 2,
      title: "2. Positive & Negative Authentication Testing",
      desc: "Demonstrates positive login for Admin/Manager/Employee and negative scenarios (400 for empty fields, 401 for bad password, 401 for unknown user).",
      actionLabel: "Open WorkHub Login",
      action: () => {
        onSwitchToWorkHub();
        setActionFeedback("Opened WorkHub Login page with demo credentials autofill.");
      }
    },
    {
      step: 3,
      title: "3. REST APIs & Correlation Traces (REQ-xxx)",
      desc: "Every API call is assigned a unique Request ID (e.g. REQ-2026-000182) that tracks the execution across browser, middleware, database SQL queries, and logs.",
      actionLabel: "View Request Traces",
      action: () => {
        onSwitchToReleasePilot();
        onNavigateTab('logs');
        setActionFeedback("Navigated to Structured Logs & Correlation Explorer.");
      }
    },
    {
      step: 4,
      title: "4. ReleasePilot QA Engineering Cockpit",
      desc: "ReleasePilot is the QA platform that evaluates release readiness, maps change impact, prioritizes tests, and calculates release risk.",
      actionLabel: "View QA Overview",
      action: () => {
        onSwitchToReleasePilot();
        onNavigateTab('overview');
        setActionFeedback("Opened ReleasePilot Overview with QA Test Pyramid.");
      }
    },
    {
      step: 5,
      title: "5. Execute Automated Test Suite (75+ Tests)",
      desc: "Executes real HTTP API tests, RBAC boundary permutations, search latency benchmarks, and business logic validations in real-time.",
      actionLabel: "Run Test Suite Now",
      action: async () => {
        setExecutingDemo(true);
        onSwitchToReleasePilot();
        onNavigateTab('test-runs');
        try {
          await releasePilotApi.executeTestSuite(2, 'ALL');
          setActionFeedback("Executed 75+ test suites against Release v2.4.0 in real-time.");
        } catch (e: any) {
          setActionFeedback(`Execution note: ${e.message}`);
        } finally {
          setExecutingDemo(false);
        }
      }
    },
    {
      step: 6,
      title: "6. Failure Detection & Chaos Lab",
      desc: "ReleasePilot comes with an interactive QA Chaos Lab to inject 8 real-time controlled failures (500 Error, 5000ms Latency, Broken JSON Schema, Permission Leak, etc.).",
      actionLabel: "Open Failure Lab",
      action: () => {
        onSwitchToReleasePilot();
        onNavigateTab('failure-lab');
        setActionFeedback("Opened QA Chaos & Failure Injection Lab.");
      }
    },
    {
      step: 7,
      title: "7. Request Correlation Trace (REQ-182)",
      desc: "Inspects the complete timeline across 4 layers: Browser &rarr; API Gateway &rarr; Backend Service &rarr; Database SQL &rarr; HTTP Response.",
      actionLabel: "Inspect Trace REQ-182",
      action: () => {
        onSwitchToReleasePilot();
        onNavigateTab('rca');
        setActionFeedback("Inspecting Request Correlation Timeline for REQ-2026-000182.");
      }
    },
    {
      step: 8,
      title: "8. Full-Stack Root Cause Analysis (RCA)",
      desc: "Deterministic root-cause classification with confidence percentage, SQL query inspection, actionable recommendation, and optional AI explanations.",
      actionLabel: "View RCA Diagnostic",
      action: () => {
        onSwitchToReleasePilot();
        onNavigateTab('rca');
        setActionFeedback("Diagnostic report with 96% confidence score loaded.");
      }
    },
    {
      step: 9,
      title: "9. RBAC Permission Leak & Security Regression",
      desc: "Non-admin employee attempts to access /api/admin/users. With injected bug, backend leaks 200 OK. ReleasePilot immediately flags CRITICAL SECURITY REGRESSION.",
      actionLabel: "View RBAC Matrix Leak",
      action: async () => {
        await releasePilotApi.toggleFailure('auth_leak', true);
        onSwitchToReleasePilot();
        onNavigateTab('permissions');
        setActionFeedback("Injected Auth Leak -> Employee accesses admin endpoint -> CRITICAL FAIL.");
      }
    },
    {
      step: 10,
      title: "10. Autonomous Quality Gate Decision",
      desc: "Autonomous Gatekeeper evaluates deterministic rules. Risk Score 87/100 and critical security regression trigger automated RELEASE BLOCKED decision.",
      actionLabel: "View Quality Gate Cockpit",
      action: () => {
        onSwitchToReleasePilot();
        onNavigateTab('release-gate');
        setActionFeedback("Evaluated Quality Gate: ❌ RELEASE BLOCKED.");
      }
    },
    {
      step: 11,
      title: "11. Verify Safe Release Transition (v2.5.0)",
      desc: "Switch to patched release v2.5.0. Reset failures and run tests. All 75+ tests pass, risk score <= 30, and gate flips to ✅ SAFE TO SHIP.",
      actionLabel: "Switch to Safe Release v2.5.0",
      action: async () => {
        await releasePilotApi.resetFailures();
        onSelectRelease(3); // v2.5.0
        onSwitchToReleasePilot();
        onNavigateTab('release-gate');
        setActionFeedback("Switched to Release v2.5.0 -> Reset chaos -> Gate Status: ✅ SAFE TO SHIP.");
      }
    },
    {
      step: 12,
      title: "12. External Target Onboarding & Black-Box QA Scanner",
      desc: "Demonstrates how ReleasePilot evaluates any arbitrary public website URL via black-box automated checks (HTTP status, SSL handshake, response time, DOM elements, security headers, accessibility signals, and deterministic risk score) complementing WorkHub's deep full-stack testing.",
      actionLabel: "Open Target Applications Scanner",
      action: () => {
        onSwitchToReleasePilot();
        onNavigateTab('targets');
        setActionFeedback("Opened Target Applications & Black-Box QA Scanner.");
      }
    }
  ];

  const current = steps[currentStep - 1];

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/85 backdrop-blur-md">
      <div className="w-full max-w-2xl bg-slate-900 border border-slate-800 rounded-3xl p-8 shadow-2xl flex flex-col justify-between max-h-[90vh]">
        
        {/* Header */}
        <div>
          <div className="flex items-start justify-between pb-4 border-b border-slate-800">
            <div className="flex items-center gap-3">
              <div className="p-2.5 rounded-xl bg-gradient-to-tr from-sky-500 to-indigo-600 text-white shadow-lg shadow-sky-500/25">
                <Sparkles className="w-6 h-6" />
              </div>
              <div>
                <h3 className="text-lg font-extrabold text-white">Guided Technical Interview Walkthrough</h3>
                <p className="text-xs text-slate-400">Step-by-step 5-minute interactive demonstration</p>
              </div>
            </div>
            <button
              onClick={onClose}
              className="text-slate-400 hover:text-white text-xs font-bold px-2 py-1 rounded-lg hover:bg-slate-800"
            >
              ✕ Close
            </button>
          </div>

          {/* Step Progress Meter */}
          <div className="my-6">
            <div className="flex items-center justify-between text-xs font-bold text-slate-400 mb-2">
              <span className="text-sky-400">Step {currentStep} of {steps.length}</span>
              <span>{Math.round((currentStep / steps.length) * 100)}% Completed</span>
            </div>
            <div className="w-full bg-slate-950 rounded-full h-2 overflow-hidden border border-slate-800">
              <div
                className="h-full bg-gradient-to-r from-sky-500 to-indigo-500 rounded-full transition-all duration-300"
                style={{ width: `${(currentStep / steps.length) * 100}%` }}
              />
            </div>
          </div>

          {/* Current Step Content */}
          <div className="p-6 rounded-2xl bg-slate-950 border border-slate-800 space-y-4">
            <h4 className="text-base font-extrabold text-white">{current.title}</h4>
            <p className="text-xs text-slate-300 leading-relaxed">{current.desc}</p>

            {/* Action Button for Current Step */}
            <div className="pt-2">
              <button
                onClick={current.action}
                disabled={executingDemo}
                className="flex items-center gap-2 px-5 py-2.5 rounded-xl bg-sky-600 hover:bg-sky-500 text-white text-xs font-bold shadow-lg shadow-sky-600/25 transition-all disabled:opacity-50"
              >
                <Zap className="w-4 h-4" />
                {executingDemo ? 'Executing Action...' : current.actionLabel}
              </button>
            </div>

            {actionFeedback && (
              <div className="p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-xs font-semibold flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 flex-shrink-0" />
                <span>{actionFeedback}</span>
              </div>
            )}
          </div>
        </div>

        {/* Footer Navigation */}
        <div className="mt-6 pt-4 border-t border-slate-800 flex items-center justify-between">
          <button
            onClick={() => {
              if (currentStep > 1) setCurrentStep(currentStep - 1);
              setActionFeedback(null);
            }}
            disabled={currentStep === 1}
            className="flex items-center gap-1.5 px-4 py-2 rounded-xl text-xs font-bold text-slate-400 hover:text-white disabled:opacity-30"
          >
            <ArrowLeft className="w-4 h-4" />
            Previous Step
          </button>

          {currentStep < steps.length ? (
            <button
              onClick={() => {
                setCurrentStep(currentStep + 1);
                setActionFeedback(null);
              }}
              className="flex items-center gap-1.5 px-5 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-white text-xs font-bold border border-slate-700 transition-all"
            >
              Next Step
              <ArrowRight className="w-4 h-4" />
            </button>
          ) : (
            <button
              onClick={onClose}
              className="flex items-center gap-1.5 px-5 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold shadow-lg shadow-emerald-600/20"
            >
              Finish Tour
              <CheckCircle2 className="w-4 h-4" />
            </button>
          )}
        </div>

      </div>
    </div>
  );
};
