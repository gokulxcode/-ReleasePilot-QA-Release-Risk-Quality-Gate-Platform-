import React, { useEffect, useState } from 'react';
import { Flame, RotateCcw, AlertTriangle, ShieldCheck, Zap, Server, Clock, FileCode, Lock, Database } from 'lucide-react';
import { releasePilotApi } from '../../services/api';
import { ChaosFailureItem } from '../../types';

interface FailureLabViewProps {
  onChaosChanged?: () => void;
  onNavigateToRca?: (scenario: string) => void;
}

export const FailureLabView: React.FC<FailureLabViewProps> = ({ onChaosChanged, onNavigateToRca }) => {
  const [failures, setFailures] = useState<ChaosFailureItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [feedback, setFeedback] = useState<string | null>(null);

  useEffect(() => {
    loadStatus();
  }, []);

  const loadStatus = async () => {
    setLoading(true);
    try {
      const res = await releasePilotApi.getFailureLabStatus();
      setFailures(res.data.failures || []);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleToggle = async (key: string, currentActive: boolean) => {
    try {
      await releasePilotApi.toggleFailure(key, !currentActive);
      setFeedback(`Failure '${key}' is now ${!currentActive ? 'ACTIVATED' : 'DEACTIVATED'}.`);
      loadStatus();
      if (onChaosChanged) onChaosChanged();
    } catch (err: any) {
      alert(`Toggle failed: ${err.message}`);
    }
  };

  const handleReset = async () => {
    try {
      await releasePilotApi.resetFailures();
      setFeedback("All chaos failure injectors have been successfully reset to normal.");
      loadStatus();
      if (onChaosChanged) onChaosChanged();
    } catch (err: any) {
      alert(`Reset failed: ${err.message}`);
    }
  };

  const getIconForCategory = (cat: string) => {
    switch (cat) {
      case 'SECURITY': return <Lock className="w-5 h-5 text-rose-400" />;
      case 'PERFORMANCE': return <Clock className="w-5 h-5 text-amber-400" />;
      case 'CONTRACT': return <FileCode className="w-5 h-5 text-indigo-400" />;
      case 'INFRASTRUCTURE': return <Database className="w-5 h-5 text-sky-400" />;
      default: return <Server className="w-5 h-5 text-emerald-400" />;
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white flex items-center gap-2">
            <Flame className="w-5 h-5 text-rose-500 animate-pulse" />
            QA Chaos / Controlled Failure Injection Lab
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Safely inject and reverse real-time software failures to evaluate how ReleasePilot autonomously detects, traces, and blocks regressions.
          </p>
        </div>

        <button
          onClick={handleReset}
          className="flex items-center gap-1.5 px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs font-bold text-white border border-slate-700 shadow-md transition-all"
        >
          <RotateCcw className="w-3.5 h-3.5" />
          Reset All Chaos to Normal
        </button>
      </div>

      {feedback && (
        <div className="p-3 rounded-lg bg-sky-500/10 border border-sky-500/30 text-sky-300 text-xs font-semibold">
          {feedback}
        </div>
      )}

      {/* Failure Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {failures.map((item) => (
          <div
            key={item.key}
            className={`p-5 rounded-2xl border transition-all flex flex-col justify-between ${
              item.is_active
                ? 'bg-rose-950/20 border-rose-500/50 shadow-lg shadow-rose-950/20'
                : 'bg-slate-900 border-slate-800 hover:border-slate-700'
            }`}
          >
            <div>
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-center gap-3">
                  <div className="p-2.5 rounded-xl bg-slate-950 border border-slate-800">
                    {getIconForCategory(item.category)}
                  </div>
                  <div>
                    <h3 className="text-sm font-bold text-white">{item.name}</h3>
                    <span className="text-[10px] font-mono text-slate-500">{item.affected_endpoint}</span>
                  </div>
                </div>

                {/* Toggle Switch */}
                <button
                  type="button"
                  onClick={() => handleToggle(item.key, item.is_active)}
                  className={`relative inline-flex h-6 w-11 flex-shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors duration-200 ease-in-out focus:outline-none ${
                    item.is_active ? 'bg-rose-600' : 'bg-slate-800'
                  }`}
                >
                  <span
                    className={`inline-block h-5 w-5 transform rounded-full bg-white shadow ring-0 transition duration-200 ease-in-out ${
                      item.is_active ? 'translate-x-5' : 'translate-x-0'
                    }`}
                  />
                </button>
              </div>

              <p className="text-xs text-slate-400 mt-3">{item.description}</p>
            </div>

            <div className="mt-4 pt-3 border-t border-slate-800/80 flex items-center justify-between text-xs">
              <span className={`font-mono font-bold text-[11px] ${item.is_active ? 'text-rose-400' : 'text-slate-500'}`}>
                {item.is_active ? '● INJECTION ACTIVE' : '○ IDLE (NORMAL)'}
              </span>

              {onNavigateToRca && item.is_active && (
                <button
                  onClick={() => onNavigateToRca(item.key)}
                  className="text-xs font-bold text-sky-400 hover:underline"
                >
                  View RCA Trace &rarr;
                </button>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
