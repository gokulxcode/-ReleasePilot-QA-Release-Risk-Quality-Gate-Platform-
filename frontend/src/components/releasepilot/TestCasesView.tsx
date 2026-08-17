import React, { useEffect, useState } from 'react';
import { FileCheck2, Sparkles, Filter, Plus, Search, ChevronRight, CheckCircle2, Shield } from 'lucide-react';
import { releasePilotApi } from '../../services/api';
import { TestCase } from '../../types';

export const TestCasesView: React.FC = () => {
  const [testCases, setTestCases] = useState<TestCase[]>([]);
  const [selectedModule, setSelectedModule] = useState<string>('ALL');
  const [selectedPriority, setSelectedPriority] = useState<string>('ALL');
  const [searchQuery, setSearchQuery] = useState('');
  const [loading, setLoading] = useState(true);

  // AI Generator Modal
  const [showAiModal, setShowAiModal] = useState(false);
  const [requirementPrompt, setRequirementPrompt] = useState('Employees can create tasks and upload attachments.');
  const [aiLoading, setAiLoading] = useState(false);
  const [generatedCases, setGeneratedCases] = useState<any[]>([]);

  useEffect(() => {
    loadTestCases();
  }, [selectedModule, selectedPriority]);

  const loadTestCases = async () => {
    setLoading(true);
    try {
      const params: any = {};
      if (selectedModule !== 'ALL') params.module = selectedModule;
      if (selectedPriority !== 'ALL') params.priority = selectedPriority;

      const res = await releasePilotApi.getTestCases(params);
      setTestCases(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleGenerateAiTests = async (e: React.FormEvent) => {
    e.preventDefault();
    setAiLoading(true);
    setGeneratedCases([]);
    try {
      const res = await releasePilotApi.generateTestCasesAi(requirementPrompt, 'TASKS');
      setGeneratedCases(res.data.test_cases || []);
    } catch (err) {
      console.error(err);
    } finally {
      setAiLoading(false);
    }
  };

  const modules = ['ALL', 'AUTH', 'RBAC', 'PROJECTS', 'TASKS', 'COMMENTS', 'SEARCH', 'CART', 'PAYMENT', 'API', 'SECURITY', 'UI'];

  const filtered = testCases.filter((tc) => {
    if (!searchQuery.trim()) return true;
    const q = searchQuery.toLowerCase();
    return tc.test_id.toLowerCase().includes(q) || tc.title.toLowerCase().includes(q) || tc.expected_result.toLowerCase().includes(q);
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white flex items-center gap-2">
            <FileCheck2 className="w-5 h-5 text-sky-400" />
            Golden Test Case Repository (75+ Tests)
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Pre-defined regression suites covering Functional, RBAC Boundaries, API Contracts, Performance SLAs, and Security.
          </p>
        </div>

        <button
          onClick={() => setShowAiModal(true)}
          className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-sky-500 to-indigo-600 hover:from-sky-400 hover:to-indigo-500 text-white text-xs font-bold shadow-lg shadow-sky-500/20 transition-all"
        >
          <Sparkles className="w-4 h-4" />
          AI Test Case Generator
        </button>
      </div>

      {/* Filters Bar */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2 flex-wrap">
          <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">Module:</span>
          {modules.map((mod) => (
            <button
              key={mod}
              onClick={() => setSelectedModule(mod)}
              className={`px-2.5 py-1 rounded text-xs font-bold transition-all ${
                selectedModule === mod
                  ? 'bg-sky-500 text-white shadow-sm'
                  : 'bg-slate-950 text-slate-400 hover:text-white border border-slate-800'
              }`}
            >
              {mod}
            </button>
          ))}
        </div>

        <div className="relative w-full sm:w-64">
          <Search className="absolute left-3 top-2.5 w-3.5 h-3.5 text-slate-500" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search test ID or title..."
            className="w-full pl-8 pr-3 py-1.5 rounded-lg bg-slate-950 border border-slate-800 text-xs text-white focus:outline-none focus:border-sky-500"
          />
        </div>
      </div>

      {/* Test Cases Table */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-xl">
        <table className="w-full text-left text-xs text-slate-300">
          <thead className="bg-slate-950/90 text-slate-400 uppercase text-[10px] font-bold tracking-wider border-b border-slate-800">
            <tr>
              <th className="p-3.5">Test ID</th>
              <th className="p-3.5">Module</th>
              <th className="p-3.5">Test Title & Steps</th>
              <th className="p-3.5">Expected Result</th>
              <th className="p-3.5">Priority</th>
              <th className="p-3.5">Type</th>
              <th className="p-3.5">Automation</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800">
            {filtered.map((tc) => (
              <tr key={tc.id} className="hover:bg-slate-800/40 transition-colors">
                <td className="p-3.5 font-mono font-bold text-sky-400 whitespace-nowrap">{tc.test_id}</td>
                <td className="p-3.5">
                  <span className="px-2 py-0.5 rounded bg-slate-950 border border-slate-800 text-[10px] font-bold text-slate-300">
                    {tc.module}
                  </span>
                </td>
                <td className="p-3.5 max-w-xs">
                  <p className="font-bold text-white">{tc.title}</p>
                  <p className="text-[11px] text-slate-400 whitespace-pre-line mt-1 line-clamp-2">{tc.steps}</p>
                </td>
                <td className="p-3.5 text-slate-300 max-w-xs">{tc.expected_result}</td>
                <td className="p-3.5">
                  <span className={`px-2 py-0.5 rounded text-[10px] font-extrabold uppercase ${
                    tc.priority === 'CRITICAL' ? 'bg-rose-500/20 text-rose-400 border border-rose-500/30' :
                    tc.priority === 'HIGH' ? 'bg-amber-500/20 text-amber-400 border border-amber-500/30' :
                    'bg-slate-800 text-slate-400'
                  }`}>
                    {tc.priority}
                  </span>
                </td>
                <td className="p-3.5 font-mono text-[11px] text-slate-400">{tc.test_type}</td>
                <td className="p-3.5">
                  <span className="text-emerald-400 font-semibold text-[11px] flex items-center gap-1">
                    <CheckCircle2 className="w-3 h-3" />
                    Automated
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* AI Test Case Generator Modal */}
      {showAiModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/85 backdrop-blur-md">
          <div className="w-full max-w-3xl bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-2xl flex flex-col max-h-[90vh]">
            <div className="flex items-start justify-between pb-3 border-b border-slate-800">
              <div className="flex items-center gap-2">
                <Sparkles className="w-5 h-5 text-sky-400" />
                <h3 className="text-base font-bold text-white">AI-Assisted QA Test Scenario Generator</h3>
              </div>
              <button
                onClick={() => setShowAiModal(false)}
                className="text-slate-400 hover:text-white text-xs font-bold"
              >
                ✕
              </button>
            </div>

            <p className="text-xs text-slate-400 my-2">
              Given a feature requirement, generates 10 comprehensive edge cases including positive paths, boundary tests, RBAC violations, and concurrency.
            </p>

            <form onSubmit={handleGenerateAiTests} className="space-y-3">
              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">Requirement Statement</label>
                <textarea
                  rows={2}
                  required
                  value={requirementPrompt}
                  onChange={(e) => setRequirementPrompt(e.target.value)}
                  placeholder="e.g. Users can transfer funds with 2FA verification"
                  className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs text-white focus:outline-none focus:border-sky-500"
                />
              </div>

              <div className="flex justify-end">
                <button
                  type="submit"
                  disabled={aiLoading}
                  className="px-4 py-2 rounded-lg bg-sky-600 hover:bg-sky-500 text-xs font-bold text-white transition-all shadow-md shadow-sky-600/20 disabled:opacity-50 flex items-center gap-2"
                >
                  {aiLoading ? 'Generating Scenarios...' : 'Generate 10 Scenarios'}
                </button>
              </div>
            </form>

            {/* Generated List */}
            <div className="flex-1 overflow-y-auto mt-4 space-y-2 border-t border-slate-800 pt-3">
              {generatedCases.length > 0 && (
                <div className="space-y-2">
                  {generatedCases.map((gc, i) => (
                    <div key={i} className="p-3 rounded-lg bg-slate-950 border border-slate-800 text-xs space-y-1">
                      <div className="flex items-center justify-between">
                        <span className="font-mono font-bold text-sky-400">{gc.test_id}</span>
                        <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-slate-800 text-slate-300">{gc.test_type}</span>
                      </div>
                      <p className="font-bold text-white">{gc.title}</p>
                      <p className="text-[11px] text-slate-400 whitespace-pre-line">{gc.steps}</p>
                      <p className="text-[11px] text-emerald-400 font-semibold">Expected: {gc.expected_result}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
