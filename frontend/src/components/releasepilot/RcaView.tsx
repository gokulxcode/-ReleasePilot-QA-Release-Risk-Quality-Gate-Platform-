import React, { useEffect, useState } from 'react';
import { SearchCode, Sparkles, CheckCircle2, AlertTriangle, ShieldAlert, Cpu, ArrowDown, Database, Globe, Server } from 'lucide-react';
import { releasePilotApi } from '../../services/api';
import { RcaReport } from '../../types';

interface RcaViewProps {
  initialScenario?: string;
}

export const RcaView: React.FC<RcaViewProps> = ({ initialScenario = 'auth_leak' }) => {
  const [scenarioKey, setScenarioKey] = useState(initialScenario);
  const [report, setReport] = useState<RcaReport | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    loadRca(scenarioKey);
  }, [scenarioKey]);

  const loadRca = async (key: string) => {
    setLoading(true);
    try {
      const res = await releasePilotApi.getRcaReport(key);
      setReport(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const getLayerIcon = (layer: string) => {
    switch (layer) {
      case 'BROWSER': return <Globe className="w-4 h-4 text-sky-400" />;
      case 'API_GATEWAY': return <Server className="w-4 h-4 text-indigo-400" />;
      case 'BACKEND_LOGIC': return <Cpu className="w-4 h-4 text-amber-400" />;
      case 'DATABASE': return <Database className="w-4 h-4 text-emerald-400" />;
      default: return <Server className="w-4 h-4 text-slate-400" />;
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white flex items-center gap-2">
            <SearchCode className="w-5 h-5 text-sky-400" />
            Full-Stack Root Cause Analysis Engine
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Correlates Request IDs across Browser &rarr; API &rarr; Backend Service &rarr; Database SQL execution traces.
          </p>
        </div>

        {/* Scenario Switcher Tabs */}
        <div className="flex items-center gap-1.5 p-1 bg-slate-900 border border-slate-800 rounded-xl overflow-x-auto">
          <button
            onClick={() => setScenarioKey('auth_leak')}
            className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-all whitespace-nowrap ${
              scenarioKey === 'auth_leak' ? 'bg-rose-500 text-white' : 'text-slate-400 hover:text-white'
            }`}
          >
            1. RBAC Leak
          </button>
          <button
            onClick={() => setScenarioKey('search_latency')}
            className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-all whitespace-nowrap ${
              scenarioKey === 'search_latency' ? 'bg-amber-500 text-white' : 'text-slate-400 hover:text-white'
            }`}
          >
            2. Search Latency
          </button>
          <button
            onClick={() => setScenarioKey('contract_mismatch')}
            className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-all whitespace-nowrap ${
              scenarioKey === 'contract_mismatch' ? 'bg-indigo-500 text-white' : 'text-slate-400 hover:text-white'
            }`}
          >
            3. Contract Mismatch
          </button>
          <button
            onClick={() => setScenarioKey('cart_mismatch')}
            className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-all whitespace-nowrap ${
              scenarioKey === 'cart_mismatch' ? 'bg-cyan-600 text-white' : 'text-slate-400 hover:text-white'
            }`}
          >
            4. Cart Total Bug
          </button>
        </div>
      </div>

      {report && (
        <div className="space-y-6">
          {/* Executive RCA Summary Card */}
          <div className="p-6 rounded-2xl bg-slate-900 border border-slate-800 shadow-xl space-y-4">
            <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 pb-4 border-b border-slate-800">
              <div>
                <div className="flex items-center gap-2.5">
                  <span className="text-xs font-mono font-bold text-sky-400">{report.request_id}</span>
                  <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-rose-500/20 text-rose-400 border border-rose-500/30">
                    {report.failure_category}
                  </span>
                </div>
                <h3 className="text-lg font-extrabold text-white mt-1">{report.scenario_title}</h3>
                <p className="text-xs text-slate-400 mt-0.5">Affected Subsystem: <strong className="text-slate-200">{report.affected_module}</strong></p>
              </div>

              {/* Confidence Meter */}
              <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 text-right">
                <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400">Diagnosis Confidence</span>
                <div className="text-2xl font-black text-emerald-400 font-mono">{report.confidence_score}%</div>
              </div>
            </div>

            {/* Root Cause & Evidence */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              <div className="p-4 rounded-xl bg-slate-950 border border-slate-800">
                <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400 block mb-1">
                  Likely Root Cause (Deterministic Evidence)
                </span>
                <p className="text-xs text-slate-200 leading-relaxed">{report.likely_root_cause}</p>
                <div className="mt-3 p-2.5 rounded bg-slate-900 border border-slate-800 text-[11px] font-mono text-slate-400">
                  {report.deterministic_evidence}
                </div>
              </div>

              <div className="p-4 rounded-xl bg-slate-950 border border-slate-800 flex flex-col justify-between">
                <div>
                  <span className="text-[10px] font-bold uppercase tracking-wider text-emerald-400 block mb-1">
                    Actionable Engineering Fix Recommendation
                  </span>
                  <p className="text-xs text-emerald-300/90 font-mono bg-emerald-950/20 p-2.5 rounded border border-emerald-500/30">
                    {report.suggested_fix}
                  </p>
                </div>

                {report.ai_insights && (
                  <div className="mt-3 pt-2 border-t border-slate-850 flex items-center gap-2 text-[11px] text-slate-400">
                    <Sparkles className="w-3.5 h-3.5 text-sky-400 flex-shrink-0" />
                    <span>{report.ai_insights}</span>
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Full-Stack Trace Timeline */}
          <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-xl space-y-4">
            <h3 className="text-sm font-bold text-white uppercase tracking-wider">
              Cross-Layer Execution Trace Timeline ({report.timeline_trace.length} Steps)
            </h3>

            <div className="space-y-3 pt-2">
              {report.timeline_trace.map((step, idx) => (
                <div key={idx} className="relative flex items-start gap-4">
                  {/* Step Icon */}
                  <div className={`p-2.5 rounded-xl border flex-shrink-0 ${
                    step.status === 'FAILURE' ? 'bg-rose-500/20 border-rose-500/40 text-rose-400' :
                    step.status === 'WARNING' ? 'bg-amber-500/20 border-amber-500/40 text-amber-400' :
                    'bg-slate-950 border-slate-800 text-slate-300'
                  }`}>
                    {getLayerIcon(step.layer)}
                  </div>

                  {/* Step Content */}
                  <div className="flex-1 p-4 rounded-xl bg-slate-950 border border-slate-800/90 space-y-1">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-bold text-white">{step.component}</span>
                        <span className="px-1.5 py-0.2 rounded text-[9px] font-mono font-bold bg-slate-900 text-slate-400">
                          {step.layer}
                        </span>
                      </div>
                      <span className="text-[10px] font-mono text-slate-500">{step.timestamp}</span>
                    </div>

                    <p className="text-xs text-slate-300">{step.detail}</p>

                    {step.payload_snippet && (
                      <div className="mt-1.5 p-2 rounded bg-slate-900 border border-slate-800 text-[11px] font-mono text-sky-300">
                        {step.payload_snippet}
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
