import React, { useEffect, useState } from 'react';
import { Bug, Plus, Filter, CheckCircle2, AlertTriangle, ShieldAlert, ArrowRight, ExternalLink } from 'lucide-react';
import { releasePilotApi } from '../../services/api';
import { Defect } from '../../types';
import { StatusBadge } from '../common/StatusBadge';

export const DefectsView: React.FC = () => {
  const [defects, setDefects] = useState<Defect[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [selectedDefect, setSelectedDefect] = useState<Defect | null>(null);

  // Form fields
  const [title, setTitle] = useState('');
  const [severity, setSeverity] = useState('HIGH');
  const [priority, setPriority] = useState('HIGH');
  const [module, setModule] = useState('RBAC');
  const [steps, setSteps] = useState('');
  const [expected, setExpected] = useState('');
  const [actual, setActual] = useState('');

  useEffect(() => {
    loadDefects();
  }, []);

  const loadDefects = async () => {
    setLoading(true);
    try {
      const res = await releasePilotApi.getDefects();
      setDefects(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateDefect = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await releasePilotApi.createDefect({
        title,
        severity,
        priority,
        module,
        environment: 'STAGING',
        steps_to_reproduce: steps,
        expected_result: expected,
        actual_result: actual,
        release_id: 2
      });
      setShowCreateModal(false);
      setTitle('');
      setSteps('');
      setExpected('');
      setActual('');
      loadDefects();
    } catch (err: any) {
      alert(`Create Defect failed: ${err.message}`);
    }
  };

  const handleUpdateStatus = async (bugId: string, newStatus: string) => {
    try {
      await releasePilotApi.updateDefect(bugId, { status: newStatus });
      loadDefects();
    } catch (err: any) {
      alert(`Update failed: ${err.message}`);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white flex items-center gap-2">
            <Bug className="w-5 h-5 text-rose-400" />
            Release Defect Lifecycle & Triage
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Defect tracking with evidence traces, severity classifications, and release blockers.
          </p>
        </div>

        <button
          onClick={() => setShowCreateModal(true)}
          className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-rose-600 hover:bg-rose-500 text-white text-xs font-bold shadow-lg shadow-rose-600/25 transition-all"
        >
          <Plus className="w-4 h-4" />
          File New Defect
        </button>
      </div>

      {/* Defects List Grid */}
      <div className="space-y-4">
        {defects.map((d) => (
          <div
            key={d.id}
            className="p-5 rounded-2xl bg-slate-900 border border-slate-800 hover:border-slate-700 transition-all space-y-3"
          >
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <div className="flex items-center gap-2.5">
                <span className="font-mono font-extrabold text-xs text-sky-400">{d.bug_id}</span>
                <StatusBadge status={d.severity} size="sm" />
                <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-slate-950 text-slate-300 border border-slate-800">
                  {d.module}
                </span>
                <span className="text-[10px] text-slate-500 font-mono">Rel: {d.release_version}</span>
              </div>

              {/* Status Select */}
              <div className="flex items-center gap-2">
                <span className="text-[11px] text-slate-400">Status:</span>
                <select
                  value={d.status}
                  onChange={(e) => handleUpdateStatus(d.bug_id, e.target.value)}
                  className="px-2.5 py-1 rounded-lg bg-slate-950 border border-slate-800 text-xs font-bold text-white focus:outline-none focus:border-sky-500 cursor-pointer"
                >
                  <option value="OPEN">OPEN</option>
                  <option value="IN_PROGRESS">IN_PROGRESS</option>
                  <option value="FIXED">FIXED</option>
                  <option value="RETEST">RETEST</option>
                  <option value="CLOSED">CLOSED</option>
                </select>
              </div>
            </div>

            <h3 className="text-sm font-bold text-white">{d.title}</h3>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs bg-slate-950 p-3 rounded-xl border border-slate-850">
              <div>
                <span className="text-[10px] font-bold uppercase text-slate-500">Steps to Reproduce</span>
                <p className="text-slate-300 whitespace-pre-line mt-0.5">{d.steps_to_reproduce}</p>
              </div>
              <div>
                <span className="text-[10px] font-bold uppercase text-slate-500">Observed vs Expected</span>
                <p className="text-rose-400 mt-0.5">Actual: {d.actual_result}</p>
                <p className="text-emerald-400 mt-0.5">Expected: {d.expected_result}</p>
              </div>
            </div>

            {d.root_cause && (
              <p className="text-[11px] text-slate-400 italic">
                Root Cause: <span className="text-slate-300">{d.root_cause}</span>
              </p>
            )}
          </div>
        ))}
      </div>

      {/* File Defect Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/85 backdrop-blur-md">
          <div className="w-full max-w-lg bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-2xl">
            <h3 className="text-base font-bold text-white mb-1">File Defect Report</h3>
            <p className="text-xs text-slate-400 mb-4">Attaches reproduction evidence and severity classification.</p>

            <form onSubmit={handleCreateDefect} className="space-y-3">
              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">Defect Title</label>
                <input
                  type="text"
                  required
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="e.g. Payment settlement deadlock on ledger table"
                  className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs text-white focus:outline-none focus:border-rose-500"
                />
              </div>

              <div className="grid grid-cols-3 gap-2">
                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Severity</label>
                  <select
                    value={severity}
                    onChange={(e) => setSeverity(e.target.value)}
                    className="w-full px-2.5 py-1.5 rounded-lg bg-slate-950 border border-slate-800 text-xs text-white"
                  >
                    <option value="CRITICAL">CRITICAL</option>
                    <option value="HIGH">HIGH</option>
                    <option value="MEDIUM">MEDIUM</option>
                    <option value="LOW">LOW</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Priority</label>
                  <select
                    value={priority}
                    onChange={(e) => setPriority(e.target.value)}
                    className="w-full px-2.5 py-1.5 rounded-lg bg-slate-950 border border-slate-800 text-xs text-white"
                  >
                    <option value="CRITICAL">CRITICAL</option>
                    <option value="HIGH">HIGH</option>
                    <option value="MEDIUM">MEDIUM</option>
                    <option value="LOW">LOW</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Module</label>
                  <select
                    value={module}
                    onChange={(e) => setModule(e.target.value)}
                    className="w-full px-2.5 py-1.5 rounded-lg bg-slate-950 border border-slate-800 text-xs text-white"
                  >
                    <option value="RBAC">RBAC</option>
                    <option value="AUTH">AUTH</option>
                    <option value="SEARCH">SEARCH</option>
                    <option value="PAYMENT">PAYMENT</option>
                    <option value="CART">CART</option>
                    <option value="CONTRACT">CONTRACT</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">Steps to Reproduce</label>
                <textarea
                  rows={2}
                  required
                  value={steps}
                  onChange={(e) => setSteps(e.target.value)}
                  placeholder="1. Login... 2. Request..."
                  className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs text-white focus:outline-none focus:border-rose-500"
                />
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Expected Result</label>
                  <input
                    type="text"
                    required
                    value={expected}
                    onChange={(e) => setExpected(e.target.value)}
                    placeholder="HTTP 403 Forbidden"
                    className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs text-white focus:outline-none focus:border-rose-500"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Actual Result</label>
                  <input
                    type="text"
                    required
                    value={actual}
                    onChange={(e) => setActual(e.target.value)}
                    placeholder="HTTP 200 OK Leaked"
                    className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs text-white focus:outline-none focus:border-rose-500"
                  />
                </div>
              </div>

              <div className="flex justify-end gap-2 pt-3">
                <button
                  type="button"
                  onClick={() => setShowCreateModal(false)}
                  className="px-3 py-1.5 rounded-lg text-xs font-semibold text-slate-400 hover:bg-slate-800"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-1.5 rounded-lg bg-rose-600 hover:bg-rose-500 text-xs font-bold text-white shadow-md shadow-rose-600/20"
                >
                  Save Defect
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
