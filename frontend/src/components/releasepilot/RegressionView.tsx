import React, { useEffect, useState } from 'react';
import { History, TrendingDown, CheckCircle2, XCircle, AlertTriangle, ShieldAlert, Layers } from 'lucide-react';
import { releasePilotApi } from '../../services/api';
import { StatusBadge } from '../common/StatusBadge';

interface RegressionViewProps {
  selectedReleaseId: number;
}

export const RegressionView: React.FC<RegressionViewProps> = ({ selectedReleaseId }) => {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadRegression();
  }, [selectedReleaseId]);

  const loadRegression = async () => {
    setLoading(true);
    try {
      const res = await releasePilotApi.getRegressionAnalysis(selectedReleaseId);
      setData(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  if (!data) {
    return <div className="p-8 text-center text-xs text-slate-500">Loading regression comparison...</div>;
  }

  const hasRegressions = data.total_regressions_detected > 0;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white flex items-center gap-2">
          <History className="w-5 h-5 text-sky-400" />
          Golden Dataset Regression Engine
        </h2>
        <p className="text-xs text-slate-400 mt-0.5">
          Compares current test execution state against golden baseline release {data.baseline_release} to detect degraded features.
        </p>
      </div>

      {/* Regression KPI Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
        <div className="p-5 rounded-2xl bg-slate-900 border border-slate-800">
          <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400">Baseline Pass Rate</span>
          <div className="text-2xl font-black text-emerald-400 font-mono mt-1">{data.baseline_pass_rate}%</div>
          <p className="text-[10px] text-slate-500 mt-0.5">Release {data.baseline_release}</p>
        </div>

        <div className="p-5 rounded-2xl bg-slate-900 border border-slate-800">
          <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400">Current Pass Rate</span>
          <div className={`text-2xl font-black font-mono mt-1 ${data.current_pass_rate < 95 ? 'text-rose-400' : 'text-emerald-400'}`}>
            {data.current_pass_rate}%
          </div>
          <p className="text-[10px] text-slate-500 mt-0.5">Release {data.current_release}</p>
        </div>

        <div className="p-5 rounded-2xl bg-slate-900 border border-slate-800">
          <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400">Pass Rate Delta</span>
          <div className={`text-2xl font-black font-mono mt-1 ${data.pass_rate_delta < 0 ? 'text-rose-400' : 'text-emerald-400'}`}>
            {data.pass_rate_delta > 0 ? `+${data.pass_rate_delta}%` : `${data.pass_rate_delta}%`}
          </div>
          <p className="text-[10px] text-slate-500 mt-0.5">Degradation index</p>
        </div>

        <div className="p-5 rounded-2xl bg-slate-900 border border-slate-800">
          <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400">Regressions Detected</span>
          <div className={`text-2xl font-black font-mono mt-1 ${hasRegressions ? 'text-rose-400' : 'text-emerald-400'}`}>
            {data.total_regressions_detected}
          </div>
          <p className="text-[10px] text-slate-500 mt-0.5">{data.critical_security_regressions} Critical Security</p>
        </div>
      </div>

      {/* Regression Matrix Table */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-xl">
        <div className="p-4 border-b border-slate-800 flex items-center justify-between">
          <h3 className="text-xs font-bold text-white uppercase tracking-wider">Golden Regression Test Comparison Matrix</h3>
          <span className="text-xs font-mono text-slate-400">{data.regression_matrix.length} Golden Tests</span>
        </div>

        <table className="w-full text-left text-xs text-slate-300">
          <thead className="bg-slate-950/90 text-slate-400 uppercase text-[10px] font-bold tracking-wider border-b border-slate-800">
            <tr>
              <th className="p-3.5">Test ID</th>
              <th className="p-3.5">Module</th>
              <th className="p-3.5">Test Title</th>
              <th className="p-3.5 text-center">Baseline ({data.baseline_release})</th>
              <th className="p-3.5 text-center">Current ({data.current_release})</th>
              <th className="p-3.5">Regression Analysis & Difference Note</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800">
            {data.regression_matrix.map((item: any, idx: number) => (
              <tr key={idx} className={`transition-colors ${item.is_regression ? 'bg-rose-950/10 hover:bg-rose-950/20' : 'hover:bg-slate-800/40'}`}>
                <td className="p-3.5 font-mono font-bold text-sky-400">{item.test_id}</td>
                <td className="p-3.5">
                  <span className="px-1.5 py-0.5 rounded text-[10px] font-bold bg-slate-950 text-slate-400 border border-slate-800">
                    {item.module}
                  </span>
                </td>
                <td className="p-3.5 font-bold text-white max-w-xs">{item.title}</td>
                <td className="p-3.5 text-center font-mono font-bold text-emerald-400">{item.baseline_status}</td>
                <td className="p-3.5 text-center font-mono font-bold">
                  <span className={item.current_status === 'PASS' ? 'text-emerald-400' : 'text-rose-400'}>
                    {item.current_status}
                  </span>
                </td>
                <td className="p-3.5">
                  {item.is_regression ? (
                    <div className="flex items-start gap-1.5 text-rose-400 font-semibold text-[11px]">
                      <AlertTriangle className="w-3.5 h-3.5 flex-shrink-0 mt-0.5" />
                      <span>{item.difference_note}</span>
                    </div>
                  ) : (
                    <span className="text-slate-500 text-[11px]">No regression (Consistent pass)</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
