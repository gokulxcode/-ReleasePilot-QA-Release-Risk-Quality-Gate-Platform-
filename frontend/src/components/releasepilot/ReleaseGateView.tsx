import React, { useEffect, useState } from 'react';
import { ShieldAlert, ShieldCheck, Printer, CheckCircle2, XCircle, AlertTriangle, FileText, Download } from 'lucide-react';
import { releasePilotApi } from '../../services/api';
import { QualityGateEvaluation } from '../../types';
import { RiskGauge } from '../common/RiskGauge';
import { StatusBadge } from '../common/StatusBadge';

interface ReleaseGateViewProps {
  selectedReleaseId: number;
}

export const ReleaseGateView: React.FC<ReleaseGateViewProps> = ({ selectedReleaseId }) => {
  const [evaluation, setEvaluation] = useState<QualityGateEvaluation | null>(null);
  const [loading, setLoading] = useState(true);
  const [showReportModal, setShowReportModal] = useState(false);
  const [reportData, setReportData] = useState<any>(null);

  useEffect(() => {
    loadGate();
  }, [selectedReleaseId]);

  const loadGate = async () => {
    setLoading(true);
    try {
      const res = await releasePilotApi.evaluateReleaseGate(selectedReleaseId);
      setEvaluation(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleOpenReport = async () => {
    try {
      const res = await releasePilotApi.getReleaseReport(selectedReleaseId);
      setReportData(res.data);
      setShowReportModal(true);
    } catch (err) {
      console.error(err);
    }
  };

  if (!evaluation) {
    return <div className="p-8 text-center text-xs text-slate-500">Evaluating quality gate rules...</div>;
  }

  const isBlocked = evaluation.decision === 'RELEASE BLOCKED';

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white flex items-center gap-2">
            <ShieldAlert className="w-5 h-5 text-sky-400" />
            Autonomous Release Quality Gate
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Evidence-based decision gate: Computes formal deployment approval against strict deterministic QA criteria.
          </p>
        </div>

        <button
          onClick={handleOpenReport}
          className="flex items-center gap-2 px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-white text-xs font-bold border border-slate-700 shadow-md transition-all"
        >
          <Printer className="w-3.5 h-3.5" />
          Export Release Sign-Off Report
        </button>
      </div>

      {/* Main Visual Decision Card */}
      <div className={`p-8 rounded-3xl border shadow-2xl transition-all ${
        isBlocked
          ? 'bg-gradient-to-br from-rose-950/50 via-slate-900 to-slate-950 border-rose-500/40 shadow-rose-950/30'
          : 'bg-gradient-to-br from-emerald-950/50 via-slate-900 to-slate-950 border-emerald-500/40 shadow-emerald-950/30'
      }`}>
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-8">
          
          <div className="flex items-start gap-6">
            <div className={`p-5 rounded-2xl ${isBlocked ? 'bg-rose-500/20 text-rose-400' : 'bg-emerald-500/20 text-emerald-400'}`}>
              {isBlocked ? <ShieldAlert className="w-12 h-12 animate-pulse" /> : <ShieldCheck className="w-12 h-12" />}
            </div>

            <div className="space-y-1.5">
              <span className="text-xs font-mono font-bold uppercase tracking-wider text-slate-400">
                Release Candidate: {evaluation.release_version}
              </span>
              <div className="flex items-center gap-3">
                <h1 className="text-3xl lg:text-4xl font-black tracking-tight text-white">
                  {isBlocked ? '❌ RELEASE BLOCKED' : '✅ SAFE TO SHIP'}
                </h1>
              </div>
              <p className="text-xs text-slate-300 max-w-xl leading-relaxed pt-1">
                {isBlocked
                  ? `Automated Gatekeeper has prohibited deployment of release candidate ${evaluation.release_version}. Critical security regressions and payment deadlock errors violate Staging Quality SLA.`
                  : `Release candidate ${evaluation.release_version} has passed all 75+ automated test suites with 0 critical defects. Approved for production cluster rollout.`}
              </p>
            </div>
          </div>

          {/* Risk Score Display */}
          <div className="flex-shrink-0 flex flex-col items-center p-5 rounded-2xl bg-slate-950/80 border border-slate-800">
            <RiskGauge score={evaluation.risk_score} size="md" />
          </div>

        </div>

        {/* Blocking Reasons Breakdown */}
        {evaluation.blocking_reasons.length > 0 && (
          <div className="mt-6 pt-6 border-t border-slate-800/80">
            <h4 className="text-xs font-bold uppercase tracking-wider text-rose-400 mb-2.5 flex items-center gap-1.5">
              <AlertTriangle className="w-3.5 h-3.5" />
              Gate Blocking Factors:
            </h4>
            <div className="space-y-2">
              {evaluation.blocking_reasons.map((reason, i) => (
                <div key={i} className="p-3 rounded-xl bg-rose-950/30 border border-rose-500/20 text-xs font-semibold text-rose-300 flex items-start gap-2">
                  <span className="text-rose-400 font-bold">•</span>
                  <span>{reason}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Deterministic Rule Audits Grid */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-xl space-y-4">
        <h3 className="text-sm font-bold text-white uppercase tracking-wider">Quality Gate Policy Rule Audits</h3>

        <div className="divide-y divide-slate-800">
          {evaluation.rule_audits.map((rule, idx) => (
            <div key={idx} className="py-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div className="flex items-start gap-3">
                <div className="mt-0.5">
                  {rule.passed ? (
                    <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                  ) : (
                    <XCircle className="w-4 h-4 text-rose-400" />
                  )}
                </div>
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-bold text-white">{rule.rule_name}</span>
                    <span className="px-1.5 py-0.2 rounded text-[9px] font-bold bg-slate-950 text-slate-400 border border-slate-800">
                      {rule.category}
                    </span>
                    {rule.is_blocking && (
                      <span className="text-[9px] font-bold text-rose-400 uppercase">Hard Blocker</span>
                    )}
                  </div>
                  <p className="text-[11px] text-slate-400 mt-0.5">{rule.explanation}</p>
                </div>
              </div>

              <div className="text-right flex-shrink-0">
                <span className={`text-xs font-mono font-bold ${rule.passed ? 'text-emerald-400' : 'text-rose-400'}`}>
                  {rule.actual_value}
                </span>
                <p className="text-[10px] text-slate-500 font-mono">Target: {rule.threshold}</p>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Printable Release Report Modal */}
      {showReportModal && reportData && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/85 backdrop-blur-md">
          <div className="w-full max-w-2xl bg-white text-slate-900 rounded-2xl p-8 shadow-2xl overflow-y-auto max-h-[90vh]">
            <div className="flex items-start justify-between border-b pb-4 mb-4">
              <div>
                <h2 className="text-xl font-extrabold text-slate-900">RELEASE QUALITY GATE REPORT</h2>
                <p className="text-xs text-slate-500 font-mono">ID: {reportData.report_id} | {reportData.generated_at}</p>
              </div>
              <button onClick={() => setShowReportModal(false)} className="text-slate-400 hover:text-slate-900 font-bold">✕</button>
            </div>

            <div className="space-y-4 text-xs text-slate-700">
              <div className="p-4 rounded-xl bg-slate-100 flex items-center justify-between">
                <div>
                  <span className="font-bold text-slate-500 uppercase text-[10px]">Release Version:</span>
                  <p className="text-base font-extrabold text-slate-900">{reportData.release}</p>
                </div>
                <div className="text-right">
                  <span className="font-bold text-slate-500 uppercase text-[10px]">Gate Decision:</span>
                  <p className={`text-base font-black ${reportData.evaluation.decision === 'RELEASE BLOCKED' ? 'text-rose-600' : 'text-emerald-600'}`}>
                    {reportData.evaluation.decision}
                  </p>
                </div>
              </div>

              <div>
                <h4 className="font-bold text-slate-900 uppercase text-[11px] mb-1">Quality Gate Audits:</h4>
                <ul className="divide-y divide-slate-200 border rounded-lg overflow-hidden">
                  {reportData.evaluation.rule_audits.map((r: any, i: number) => (
                    <li key={i} className="p-2.5 flex justify-between bg-slate-50">
                      <span className="font-semibold">{r.rule_name}</span>
                      <span className={r.passed ? 'text-emerald-600 font-bold' : 'text-rose-600 font-bold'}>
                        {r.passed ? 'PASS' : 'FAIL'} ({r.actual_value})
                      </span>
                    </li>
                  ))}
                </ul>
              </div>

              <div className="pt-4 border-t flex justify-end gap-2">
                <button
                  onClick={() => window.print()}
                  className="px-4 py-2 rounded-lg bg-slate-900 text-white font-bold text-xs"
                >
                  Print / Save PDF
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
