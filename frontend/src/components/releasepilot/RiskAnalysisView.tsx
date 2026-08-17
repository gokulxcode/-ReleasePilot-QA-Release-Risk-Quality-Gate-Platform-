import React, { useEffect, useState } from 'react';
import { Gauge, ShieldAlert, CheckCircle2, AlertTriangle, Scale, Cpu, ArrowRight } from 'lucide-react';
import { releasePilotApi } from '../../services/api';
import { RiskGauge } from '../common/RiskGauge';
import { StatusBadge } from '../common/StatusBadge';

interface RiskAnalysisViewProps {
  selectedReleaseId: number;
}

export const RiskAnalysisView: React.FC<RiskAnalysisViewProps> = ({ selectedReleaseId }) => {
  const [assessment, setAssessment] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    loadRisk();
  }, [selectedReleaseId]);

  const loadRisk = async () => {
    setLoading(true);
    try {
      const res = await releasePilotApi.getRiskAssessment(selectedReleaseId);
      setAssessment(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  if (!assessment) {
    return <div className="p-8 text-center text-xs text-slate-500">Loading risk assessment...</div>;
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white flex items-center gap-2">
          <Gauge className="w-5 h-5 text-sky-400" />
          Deterministic Risk Scoring Engine
        </h2>
        <p className="text-xs text-slate-400 mt-0.5">
          Objective, multi-factor risk computation ensuring release gates are governed by deterministic rules rather than stochastic hallucination.
        </p>
      </div>

      {/* Top Overview: Risk Gauge & Gate Decision */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Gauge Card */}
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 flex flex-col items-center justify-center text-center shadow-xl">
          <span className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-2">Calculated Release Risk</span>
          <RiskGauge score={assessment.risk_score} size="lg" />
          <div className="mt-4 pt-3 border-t border-slate-800 w-full flex items-center justify-between text-xs">
            <span className="text-slate-400">Target Version:</span>
            <span className="font-bold text-white">{assessment.release_version}</span>
          </div>
        </div>

        {/* Quality Gate Status */}
        <div className="lg:col-span-2 bg-slate-900 border border-slate-800 rounded-2xl p-6 flex flex-col justify-between shadow-xl">
          <div>
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase tracking-wider text-slate-400">Quality Gate Evaluation</span>
              <StatusBadge status={assessment.gate_decision === 'BLOCK' ? 'RELEASE BLOCKED' : 'SAFE TO SHIP'} size="md" />
            </div>

            <h3 className="text-xl font-extrabold text-white mt-2">
              {assessment.gate_decision === 'BLOCK' ? 'Automated Deployment Block Triggered' : 'Release Quality Threshold Satisfied'}
            </h3>

            <p className="text-xs text-slate-400 mt-1 leading-relaxed">
              {assessment.gate_decision === 'BLOCK'
                ? 'Deterministic policy rules require immediate remediation of blocking authorization regressions and critical failures before shipment.'
                : 'All multi-factor risk weights remain below the maximum allowable threshold (Score <= 30).'}
            </p>
          </div>

          <div className="mt-4 p-4 rounded-xl bg-slate-950 border border-slate-800">
            <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400 block mb-2">
              Actionable Recommendations
            </span>
            <ul className="space-y-1.5 text-xs text-slate-300">
              {assessment.recommendations.map((rec: string, i: number) => (
                <li key={i} className="flex items-start gap-2">
                  <span className="text-sky-400 mt-0.5">•</span>
                  <span>{rec}</span>
                </li>
              ))}
            </ul>
          </div>

          {/* Gemini AI Summary */}
          {assessment.ai_summary && (
            <div className="mt-3 p-4 rounded-xl bg-gradient-to-r from-sky-950/40 to-indigo-950/40 border border-sky-500/25">
              <div className="flex items-center gap-2 mb-1">
                <span className="text-[10px] font-extrabold uppercase tracking-wider text-sky-400">🤖 Gemini AI Executive Summary</span>
                <span className="px-1.5 py-0.5 rounded text-[9px] font-bold bg-sky-500/20 text-sky-300 border border-sky-500/30">LIVE AI</span>
              </div>
              <p className="text-xs text-slate-200 leading-relaxed italic">{assessment.ai_summary.replace('🤖 AI Risk Summary: ', '')}</p>
            </div>
          )}
        </div>

      </div>

      {/* Factor Breakdown Grid */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-xl space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-sm font-bold text-white uppercase tracking-wider">Multi-Factor Weight Breakdown</h3>
            <p className="text-xs text-slate-400 mt-0.5">Sum of weighted factors determines composite risk score (0 - 100)</p>
          </div>
          <span className="px-2.5 py-1 rounded text-xs font-mono font-bold bg-sky-500/10 text-sky-400 border border-sky-500/20">
            Total Score: {assessment.risk_score} / 100
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
          {assessment.factors.map((factor: any, idx: number) => (
            <div key={idx} className="p-4 rounded-xl bg-slate-950 border border-slate-800 hover:border-slate-700 transition-all flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-white">{factor.name}</span>
                  <span className="text-xs font-mono font-bold text-sky-400">
                    +{factor.score_contribution} pts (Weight: {factor.weight}%)
                  </span>
                </div>
                <p className="text-xs text-slate-400 mt-2">{factor.description}</p>
              </div>

              {/* Progress bar */}
              <div className="mt-4 pt-3 border-t border-slate-850">
                <div className="w-full bg-slate-800 rounded-full h-1.5 overflow-hidden">
                  <div
                    className={`h-full rounded-full ${
                      factor.status === 'CRITICAL' ? 'bg-rose-500' :
                      factor.status === 'WARNING' ? 'bg-amber-500' : 'bg-emerald-500'
                    }`}
                    style={{ width: `${(factor.score_contribution / factor.weight) * 100}%` }}
                  />
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
