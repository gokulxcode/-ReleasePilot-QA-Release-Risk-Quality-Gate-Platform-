import React, { useEffect, useState } from 'react';
import { BarChart3, TrendingUp, Layers, Activity, Clock, ShieldCheck, AlertTriangle } from 'lucide-react';
import { releasePilotApi } from '../../services/api';

export const ObservabilityView: React.FC = () => {
  const [metrics, setMetrics] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadMetrics();
  }, []);

  const loadMetrics = async () => {
    setLoading(true);
    try {
      const res = await releasePilotApi.getObservabilityMetrics();
      setMetrics(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  if (!metrics) {
    return <div className="p-8 text-center text-xs text-slate-500">Loading observability telemetry...</div>;
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white flex items-center gap-2">
          <BarChart3 className="w-5 h-5 text-sky-400" />
          QA Observability & Release Telemetry
        </h2>
        <p className="text-xs text-slate-400 mt-0.5">
          Comprehensive release health metrics, test pyramid distributions, error rate curves, and latency percentiles.
        </p>
      </div>

      {/* Release History Trend Table */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-xl space-y-4">
        <h3 className="text-sm font-bold text-white uppercase tracking-wider">Release Pass Rate & Risk Score Trajectory</h3>

        <div className="grid grid-cols-1 sm:grid-cols-4 gap-4 pt-2">
          {(metrics.trends || []).map((t: any, idx: number) => (
            <div key={idx} className="p-4 rounded-xl bg-slate-950 border border-slate-800 space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-white">{t.release}</span>
                <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                  t.decision === 'SHIP' ? 'bg-emerald-500/20 text-emerald-400' : 'bg-rose-500/20 text-rose-400'
                }`}>
                  {t.decision}
                </span>
              </div>
              <div className="flex justify-between text-xs">
                <span className="text-slate-400">Pass Rate:</span>
                <span className="font-mono font-bold text-white">{t.pass_rate}%</span>
              </div>
              <div className="flex justify-between text-xs">
                <span className="text-slate-400">Risk Score:</span>
                <span className={`font-mono font-bold ${t.risk_score > 60 ? 'text-rose-400' : 'text-emerald-400'}`}>
                  {t.risk_score} / 100
                </span>
              </div>
              <div className="flex justify-between text-xs">
                <span className="text-slate-400">Avg Latency:</span>
                <span className="font-mono text-slate-300">{t.avg_latency_ms} ms</span>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Latency Percentiles & Failure Categories */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        
        {/* Latency SLAs */}
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 space-y-4 shadow-xl">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-white uppercase tracking-wider">API Latency Percentiles</h3>
            <Clock className="w-4 h-4 text-sky-400" />
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-2">
            <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 text-center">
              <span className="text-[10px] font-bold uppercase text-slate-500">P50 (Median)</span>
              <p className="text-lg font-mono font-bold text-emerald-400 mt-1">{metrics.latency_percentiles.p50} ms</p>
            </div>
            <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 text-center">
              <span className="text-[10px] font-bold uppercase text-slate-500">P90</span>
              <p className="text-lg font-mono font-bold text-sky-400 mt-1">{metrics.latency_percentiles.p90} ms</p>
            </div>
            <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 text-center">
              <span className="text-[10px] font-bold uppercase text-slate-500">P95 (SLA)</span>
              <p className="text-lg font-mono font-bold text-amber-400 mt-1">{metrics.latency_percentiles.p95} ms</p>
            </div>
            <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 text-center">
              <span className="text-[10px] font-bold uppercase text-slate-500">P99 (Max Spike)</span>
              <p className="text-lg font-mono font-bold text-rose-400 mt-1">{metrics.latency_percentiles.p99} ms</p>
            </div>
          </div>
        </div>

        {/* Failure Categories Breakdown */}
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 space-y-4 shadow-xl">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-white uppercase tracking-wider">Failure Category Distribution</h3>
            <AlertTriangle className="w-4 h-4 text-amber-400" />
          </div>

          <div className="space-y-3 pt-2">
            {(metrics.failure_categories || []).map((cat: any, i: number) => (
              <div key={i} className="space-y-1">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-semibold text-slate-200">{cat.category}</span>
                  <span className="font-mono font-bold text-slate-400">{cat.percentage}% ({cat.count} issues)</span>
                </div>
                <div className="w-full bg-slate-950 rounded-full h-2 overflow-hidden border border-slate-800">
                  <div className="h-full rounded-full" style={{ width: `${cat.percentage}%`, backgroundColor: cat.color }} />
                </div>
              </div>
            ))}
          </div>
        </div>

      </div>
    </div>
  );
};
