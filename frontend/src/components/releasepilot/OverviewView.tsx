import React from 'react';
import { 
  ShieldAlert, 
  CheckCircle2, 
  XCircle, 
  AlertTriangle, 
  Play, 
  Flame, 
  Layers, 
  ArrowRight,
  TrendingDown,
  Clock,
  ExternalLink
} from 'lucide-react';
import { Release, TestRunSummary } from '../../types';
import { MetricCard } from '../common/MetricCard';
import { RiskGauge } from '../common/RiskGauge';
import { StatusBadge } from '../common/StatusBadge';

interface OverviewViewProps {
  release: Release;
  latestRun: TestRunSummary | null;
  onNavigate: (tab: any) => void;
  onExecuteSuite: () => void;
}

export const OverviewView: React.FC<OverviewViewProps> = ({
  release,
  latestRun,
  onNavigate,
  onExecuteSuite
}) => {
  const isBlocked = release.decision === 'BLOCK' || (latestRun && latestRun.failed > 0);
  const passRate = latestRun && latestRun.total_tests > 0 
    ? Math.round((latestRun.passed / latestRun.total_tests) * 100)
    : (release.version === 'v2.4.0' ? 88 : 100);

  return (
    <div className="space-y-6">
      {/* Top Banner: Release Decision Cockpit */}
      <div className={`p-6 rounded-2xl border transition-all ${
        isBlocked
          ? 'bg-gradient-to-r from-rose-950/40 via-slate-900 to-slate-900 border-rose-500/30 shadow-2xl shadow-rose-950/20'
          : 'bg-gradient-to-r from-emerald-950/40 via-slate-900 to-slate-900 border-emerald-500/30 shadow-2xl shadow-emerald-950/20'
      }`}>
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          <div className="flex items-start gap-4">
            <div className={`p-4 rounded-xl ${isBlocked ? 'bg-rose-500/20 text-rose-400' : 'bg-emerald-500/20 text-emerald-400'}`}>
              {isBlocked ? <ShieldAlert className="w-8 h-8 animate-pulse" /> : <CheckCircle2 className="w-8 h-8" />}
            </div>
            <div>
              <div className="flex items-center gap-3">
                <span className="text-xs font-mono font-bold uppercase tracking-wider text-slate-400">
                  Target Release: {release.version} ({release.environment})
                </span>
                <StatusBadge status={release.decision === 'BLOCK' ? 'RELEASE BLOCKED' : 'SAFE TO SHIP'} size="lg" />
              </div>
              <h1 className="text-2xl lg:text-3xl font-extrabold text-white mt-1">
                {isBlocked ? 'Autonomous Release Quality Gate: BLOCKED' : 'Autonomous Release Quality Gate: APPROVED'}
              </h1>
              <p className="text-xs text-slate-400 mt-1 max-w-2xl">
                {isBlocked
                  ? 'Critical quality blockers detected: RBAC authorization boundary leak, API contract schema regression, and payment settlement failure. Production deployment is prohibited.'
                  : 'All automated quality gate criteria satisfied: zero critical regressions, 100% RBAC integrity, schema compliance, and low risk score.'}
              </p>
            </div>
          </div>

          {/* Quick Actions */}
          <div className="flex items-center gap-3">
            <button
              onClick={onExecuteSuite}
              className="px-5 py-3 rounded-xl bg-sky-600 hover:bg-sky-500 text-white font-bold text-xs shadow-lg shadow-sky-600/25 transition-all flex items-center gap-2"
            >
              <Play className="w-4 h-4 fill-white" />
              Run Full Test Suite (75+ Tests)
            </button>
            <button
              onClick={() => onNavigate('release-gate')}
              className="px-4 py-3 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-bold border border-slate-700 transition-all flex items-center gap-1.5"
            >
              Gate Analysis &rarr;
            </button>
          </div>
        </div>
      </div>

      {/* KPI Grid + Risk Score Gauge */}
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        
        {/* Left 3 columns: KPI Cards */}
        <div className="lg:col-span-3 grid grid-cols-1 sm:grid-cols-3 gap-4">
          <MetricCard
            title="Total Tests Executed"
            value={latestRun?.total_tests ?? 75}
            subtitle={`Pass Rate: ${passRate}%`}
            icon={<Layers className="w-5 h-5" />}
            trend={{ value: `${passRate}% Passed`, isPositive: passRate >= 95 }}
            highlightColor={passRate >= 95 ? 'success' : 'danger'}
            onClick={() => onNavigate('test-runs')}
          />
          <MetricCard
            title="Critical Failures"
            value={isBlocked ? 2 : 0}
            subtitle={isBlocked ? 'RBAC & Payment Failures' : 'Zero blockers'}
            icon={<XCircle className="w-5 h-5" />}
            highlightColor={isBlocked ? 'danger' : 'success'}
            onClick={() => onNavigate('rca')}
          />
          <MetricCard
            title="Regression Defects"
            value={isBlocked ? 4 : 0}
            subtitle={isBlocked ? '4 Active regressions' : 'All suites green'}
            icon={<AlertTriangle className="w-5 h-5" />}
            highlightColor={isBlocked ? 'warning' : 'success'}
            onClick={() => onNavigate('regression')}
          />
          <MetricCard
            title="Security / RBAC Failures"
            value={isBlocked ? 1 : 0}
            subtitle={isBlocked ? 'Admin privilege leak' : '100% RBAC Enforced'}
            icon={<ShieldAlert className="w-5 h-5" />}
            highlightColor={isBlocked ? 'danger' : 'success'}
            onClick={() => onNavigate('permissions')}
          />
          <MetricCard
            title="API Contract Status"
            value={isBlocked ? 'MISMATCH' : 'VALID'}
            subtitle={isBlocked ? 'Schema field renamed' : 'OpenAPI Spec aligned'}
            icon={<CheckCircle2 className="w-5 h-5" />}
            highlightColor={isBlocked ? 'warning' : 'success'}
            onClick={() => onNavigate('api-monitor')}
          />
          <MetricCard
            title="Search Latency SLA"
            value={isBlocked ? '5020 ms' : '280 ms'}
            subtitle={isBlocked ? 'Exceeds 500ms SLA (+1566%)' : 'Within 500ms budget'}
            icon={<Clock className="w-5 h-5" />}
            highlightColor={isBlocked ? 'warning' : 'success'}
            onClick={() => onNavigate('failure-lab')}
          />
        </div>

        {/* Right 1 column: Risk Score Gauge */}
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 flex flex-col items-center justify-center text-center shadow-xl">
          <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-2">Deterministic Risk Score</h3>
          <RiskGauge score={release.risk_score || (isBlocked ? 87 : 14)} size="lg" />
          <p className="text-[11px] text-slate-400 mt-4 leading-relaxed">
            Computed by weighted multi-factor risk engine: Component Surface (20%), Failure Rate (35%), RBAC Integrity (25%), Contract SLA (20%).
          </p>
          <button
            onClick={() => onNavigate('risk')}
            className="mt-4 text-xs font-bold text-sky-400 hover:underline flex items-center gap-1"
          >
            View Weight Breakdown &rarr;
          </button>
        </div>
      </div>

      {/* QA Test Pyramid & Impact Summary */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        
        {/* QA Test Pyramid Visualizer */}
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-sm font-bold text-white uppercase tracking-wider">QA Test Pyramid Distribution</h3>
              <p className="text-[11px] text-slate-400 mt-0.5">High volume low-level unit tests & fast feedback API suites</p>
            </div>
            <span className="text-[10px] font-mono text-emerald-400 font-bold">Total: 104 Tests</span>
          </div>

          <div className="space-y-3 py-2">
            {/* Top: UI / E2E */}
            <div className="mx-auto w-3/5 p-3 rounded-lg bg-amber-500/10 border border-amber-500/30 text-center">
              <div className="flex items-center justify-between text-xs font-bold text-amber-400">
                <span>UI & E2E (Playwright)</span>
                <span>16 Tests (15%)</span>
              </div>
              <p className="text-[10px] text-slate-400 mt-0.5">Cross-browser: Chromium, Firefox, WebKit</p>
            </div>

            {/* Middle: API / Integration */}
            <div className="mx-auto w-4/5 p-3 rounded-lg bg-sky-500/10 border border-sky-500/30 text-center">
              <div className="flex items-center justify-between text-xs font-bold text-sky-400">
                <span>API & RBAC Contracts</span>
                <span>36 Tests (35%)</span>
              </div>
              <p className="text-[10px] text-slate-400 mt-0.5">REST APIs, JWT, Idempotency & Schema Validation</p>
            </div>

            {/* Bottom: Unit & Logic */}
            <div className="w-full p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-center">
              <div className="flex items-center justify-between text-xs font-bold text-emerald-400">
                <span>Backend Unit & Business Logic</span>
                <span>52 Tests (50%)</span>
              </div>
              <p className="text-[10px] text-slate-400 mt-0.5">Pytest, Model Validators, Database Constraints</p>
            </div>
          </div>
        </div>

        {/* Changed Components & Impact Summary */}
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-bold text-white uppercase tracking-wider">Release Change Surface</h3>
              <button onClick={() => onNavigate('releases')} className="text-xs font-bold text-sky-400 hover:underline">
                Impact Graph &rarr;
              </button>
            </div>

            <p className="text-xs text-slate-400 mb-4">{release.commit_summary || 'No commit summary.'}</p>

            <div className="space-y-2.5">
              {(release.changed_components || []).map((comp, idx) => (
                <div key={idx} className="p-3 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span className="w-2 h-2 rounded-full bg-sky-400" />
                    <span className="text-xs font-bold text-white">{comp}</span>
                  </div>
                  <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-rose-500/10 text-rose-400 border border-rose-500/20">
                    HIGH IMPACT
                  </span>
                </div>
              ))}
            </div>
          </div>

          <div className="mt-4 pt-3 border-t border-slate-800 flex items-center justify-between text-xs text-slate-400">
            <span>Risk-Based Testing Prioritization: Active</span>
            <button onClick={() => onNavigate('failure-lab')} className="text-amber-400 font-bold hover:underline flex items-center gap-1">
              <Flame className="w-3.5 h-3.5" />
              Open Failure Lab
            </button>
          </div>
        </div>

      </div>
    </div>
  );
};
