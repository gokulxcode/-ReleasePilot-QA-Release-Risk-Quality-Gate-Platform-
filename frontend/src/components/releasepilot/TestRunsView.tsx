import React, { useEffect, useState } from 'react';
import { Play, RefreshCw, Layers, CheckCircle2, XCircle, Clock, AlertTriangle, ChevronDown, ChevronRight, Terminal } from 'lucide-react';
import { releasePilotApi } from '../../services/api';
import { TestRunSummary, TestResultDetail } from '../../types';
import { StatusBadge } from '../common/StatusBadge';

interface TestRunsViewProps {
  selectedReleaseId: number;
  onRefreshReleases?: () => void;
}

export const TestRunsView: React.FC<TestRunsViewProps> = ({ selectedReleaseId, onRefreshReleases }) => {
  const [runs, setRuns] = useState<any[]>([]);
  const [activeRunDetail, setActiveRunDetail] = useState<TestRunSummary | null>(null);
  const [isExecuting, setIsExecuting] = useState(false);
  const [selectedSuite, setSelectedSuite] = useState('ALL');
  const [loading, setLoading] = useState(false);
  const [filterStatus, setFilterStatus] = useState<string>('ALL');

  useEffect(() => {
    loadRuns();
  }, [selectedReleaseId]);

  const loadRuns = async () => {
    setLoading(true);
    try {
      const res = await releasePilotApi.getTestRuns(selectedReleaseId);
      setRuns(res.data);
      if (res.data.length > 0) {
        const detailRes = await releasePilotApi.getTestRunDetails(res.data[0].run_id);
        setActiveRunDetail(detailRes.data);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleExecute = async () => {
    setIsExecuting(true);
    try {
      const res = await releasePilotApi.executeTestSuite(selectedReleaseId, selectedSuite);
      setActiveRunDetail(res.data);
      loadRuns();
      if (onRefreshReleases) onRefreshReleases();
    } catch (err: any) {
      alert(`Test Execution Failed: ${err.message}`);
    } finally {
      setIsExecuting(false);
    }
  };

  const handleSelectRun = async (runId: string) => {
    try {
      const res = await releasePilotApi.getTestRunDetails(runId);
      setActiveRunDetail(res.data);
    } catch (err) {
      console.error(err);
    }
  };

  const filteredResults = (activeRunDetail?.results || []).filter((r) => {
    if (filterStatus === 'ALL') return true;
    return r.status === filterStatus;
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white flex items-center gap-2">
            <Play className="w-5 h-5 text-sky-400 fill-sky-400" />
            Autonomous Test Execution Engine
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Executes real-time automated HTTP, Pytest, and Playwright verification suites against the running WorkHub cluster.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <select
            value={selectedSuite}
            onChange={(e) => setSelectedSuite(e.target.value)}
            className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-800 text-xs font-bold text-white focus:outline-none focus:border-sky-500"
          >
            <option value="ALL">Full Regression Suite (ALL)</option>
            <option value="AUTH">Authentication Suite</option>
            <option value="RBAC">RBAC Permission Matrix</option>
            <option value="SEARCH">Search SLA Benchmark</option>
            <option value="CART">Cart & Checkout Arithmetic</option>
            <option value="API">API Contract Suite</option>
          </select>

          <button
            onClick={handleExecute}
            disabled={isExecuting}
            className="flex items-center gap-2 px-4 py-2 rounded-xl bg-sky-600 hover:bg-sky-500 text-white text-xs font-bold shadow-lg shadow-sky-600/25 transition-all disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isExecuting ? 'animate-spin' : ''}`} />
            {isExecuting ? 'Executing Suite...' : 'Trigger Run'}
          </button>
        </div>
      </div>

      {/* Execution Summary Bar */}
      {activeRunDetail && (
        <div className="p-6 rounded-2xl bg-slate-900 border border-slate-800 shadow-xl space-y-4">
          <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 pb-4 border-b border-slate-800">
            <div>
              <div className="flex items-center gap-2">
                <span className="text-xs font-mono font-bold text-sky-400">{activeRunDetail.run_id}</span>
                <StatusBadge status={activeRunDetail.failed === 0 ? 'PASSED' : 'FAILED'} size="sm" />
              </div>
              <p className="text-xs text-slate-400 mt-1">
                Release: <strong className="text-white">{activeRunDetail.release_version}</strong> | Duration:{' '}
                <strong className="text-white font-mono">{activeRunDetail.duration_ms} ms</strong> | Completed:{' '}
                <span className="text-slate-400">{new Date(activeRunDetail.completed_at).toLocaleTimeString()}</span>
              </p>
            </div>

            {/* Counts Badges */}
            <div className="flex items-center gap-2">
              <div className="px-3 py-1.5 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-xs font-bold flex items-center gap-1.5">
                <CheckCircle2 className="w-3.5 h-3.5" />
                <span>{activeRunDetail.passed} Passed</span>
              </div>
              <div className={`px-3 py-1.5 rounded-lg border text-xs font-bold flex items-center gap-1.5 ${
                activeRunDetail.failed > 0
                  ? 'bg-rose-500/10 border-rose-500/30 text-rose-400 animate-pulse'
                  : 'bg-slate-800 border-slate-700 text-slate-400'
              }`}>
                <XCircle className="w-3.5 h-3.5" />
                <span>{activeRunDetail.failed} Failed</span>
              </div>
              <div className="px-3 py-1.5 rounded-lg bg-slate-800 border border-slate-700 text-slate-400 text-xs font-bold">
                <span>{activeRunDetail.total_tests} Total</span>
              </div>
            </div>
          </div>

          {/* Results Filter Bar */}
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">Filter:</span>
              <button
                onClick={() => setFilterStatus('ALL')}
                className={`px-2.5 py-1 rounded text-xs font-bold ${
                  filterStatus === 'ALL' ? 'bg-sky-500 text-white' : 'bg-slate-950 text-slate-400 border border-slate-800'
                }`}
              >
                All ({activeRunDetail.results.length})
              </button>
              <button
                onClick={() => setFilterStatus('FAIL')}
                className={`px-2.5 py-1 rounded text-xs font-bold ${
                  filterStatus === 'FAIL' ? 'bg-rose-500 text-white' : 'bg-slate-950 text-slate-400 border border-slate-800'
                }`}
              >
                Failed ({activeRunDetail.failed})
              </button>
              <button
                onClick={() => setFilterStatus('PASS')}
                className={`px-2.5 py-1 rounded text-xs font-bold ${
                  filterStatus === 'PASS' ? 'bg-emerald-500 text-white' : 'bg-slate-950 text-slate-400 border border-slate-800'
                }`}
              >
                Passed ({activeRunDetail.passed})
              </button>
            </div>
          </div>

          {/* Test Case Results Grid */}
          <div className="divide-y divide-slate-800 max-h-[500px] overflow-y-auto border border-slate-800 rounded-xl bg-slate-950">
            {filteredResults.map((res, idx) => (
              <div key={idx} className="p-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-2 hover:bg-slate-900/40 transition-colors">
                <div className="flex items-start gap-3">
                  <div className="mt-0.5">
                    {res.status === 'PASS' ? (
                      <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                    ) : (
                      <XCircle className="w-4 h-4 text-rose-400" />
                    )}
                  </div>
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-mono font-bold text-xs text-sky-400">{res.test_id}</span>
                      <span className="text-xs font-bold text-white">{res.title}</span>
                      <span className="px-1.5 py-0.5 rounded text-[9px] font-bold bg-slate-800 text-slate-400">{res.module}</span>
                    </div>
                    {res.error_message && (
                      <p className="text-[11px] font-mono text-rose-400 mt-1 font-semibold">
                        {res.error_message}
                      </p>
                    )}
                    {res.request_id && (
                      <p className="text-[10px] font-mono text-slate-500 mt-0.5">
                        Trace: <span className="text-sky-400 font-bold">{res.request_id}</span>
                      </p>
                    )}
                  </div>
                </div>

                <div className="flex items-center gap-3 self-end sm:self-center">
                  <span className="text-xs font-mono text-slate-400">{res.duration_ms} ms</span>
                  <StatusBadge status={res.status} size="sm" />
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
