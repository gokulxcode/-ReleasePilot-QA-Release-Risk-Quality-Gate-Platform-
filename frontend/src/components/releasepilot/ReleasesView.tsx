import React, { useEffect, useState } from 'react';
import { GitBranch, ShieldAlert, CheckCircle2, ArrowRight, Layers, AlertTriangle } from 'lucide-react';
import { releasePilotApi } from '../../services/api';
import { Release } from '../../types';
import { StatusBadge } from '../common/StatusBadge';

interface ReleasesViewProps {
  releases: Release[];
  selectedReleaseId: number;
  onSelectRelease: (id: number) => void;
}

export const ReleasesView: React.FC<ReleasesViewProps> = ({
  releases,
  selectedReleaseId,
  onSelectRelease
}) => {
  const [releaseDetail, setReleaseDetail] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    loadReleaseDetail(selectedReleaseId);
  }, [selectedReleaseId]);

  const loadReleaseDetail = async (id: number) => {
    setLoading(true);
    try {
      const res = await releasePilotApi.getRelease(id);
      setReleaseDetail(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white flex items-center gap-2">
          <GitBranch className="w-5 h-5 text-sky-400" />
          Release Management & Change Impact Analyzer
        </h2>
        <p className="text-xs text-slate-400 mt-0.5">
          Risk-Based Testing: Maps changed codebase components to downstream API dependencies and affected business workflows.
        </p>
      </div>

      {/* Releases Cards Row */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {releases.map((rel) => {
          const isSelected = rel.id === selectedReleaseId;
          const isBlock = rel.decision === 'BLOCK';
          return (
            <div
              key={rel.id}
              onClick={() => onSelectRelease(rel.id)}
              className={`p-5 rounded-2xl border cursor-pointer transition-all ${
                isSelected
                  ? 'bg-slate-900 border-sky-500 shadow-xl shadow-sky-500/10'
                  : 'bg-slate-950 border-slate-800 hover:border-slate-700'
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="text-base font-extrabold text-white">{rel.version}</span>
                <StatusBadge status={rel.decision === 'BLOCK' ? 'RELEASE BLOCKED' : 'SAFE TO SHIP'} size="sm" />
              </div>
              <p className="text-xs text-slate-400 mt-1">{rel.environment} Environment</p>
              <div className="mt-4 pt-3 border-t border-slate-800/80 flex items-center justify-between text-xs">
                <span className="text-slate-400">Risk Score:</span>
                <span className={`font-mono font-bold ${isBlock ? 'text-rose-400' : 'text-emerald-400'}`}>
                  {rel.risk_score} / 100
                </span>
              </div>
            </div>
          );
        })}
      </div>

      {/* Change Impact Analysis Graph */}
      {releaseDetail && (
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-xl space-y-6">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-4 border-b border-slate-800">
            <div>
              <div className="flex items-center gap-2">
                <h3 className="text-base font-bold text-white">Change Impact Analysis for {releaseDetail.version}</h3>
                <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-sky-500/20 text-sky-400 border border-sky-500/30">
                  {releaseDetail.changed_components?.length || 0} Changed Components
                </span>
              </div>
              <p className="text-xs text-slate-400 mt-1">{releaseDetail.commit_summary}</p>
            </div>
          </div>

          {/* Component Dependency Flow Cards */}
          <div className="space-y-4">
            <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider">
              Affected Workflows & Automated Test Mapping
            </h4>

            {(releaseDetail.impact_analysis || []).map((node: any, idx: number) => (
              <div key={idx} className="p-5 rounded-xl bg-slate-950 border border-slate-800 hover:border-slate-700 transition-all">
                <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                  
                  {/* Step 1: Changed Component */}
                  <div className="flex items-center gap-3">
                    <div className="p-3 rounded-lg bg-sky-500/10 border border-sky-500/20 text-sky-400 font-mono font-bold text-xs">
                      {node.component}
                    </div>
                    <ArrowRight className="w-4 h-4 text-slate-600 hidden lg:block" />
                  </div>

                  {/* Step 2: Downstream APIs */}
                  <div className="flex-1">
                    <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500">Affected REST Endpoints</span>
                    <div className="flex flex-wrap gap-1.5 mt-1">
                      {node.affected_apis.map((api: string, i: number) => (
                        <span key={i} className="px-2 py-0.5 rounded bg-slate-900 border border-slate-800 text-[11px] font-mono text-slate-300">
                          {api}
                        </span>
                      ))}
                    </div>
                  </div>

                  <ArrowRight className="w-4 h-4 text-slate-600 hidden lg:block" />

                  {/* Step 3: Workflows */}
                  <div className="flex-1">
                    <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500">Affected User Workflows</span>
                    <div className="flex flex-wrap gap-1.5 mt-1">
                      {node.affected_workflows.map((wf: string, i: number) => (
                        <span key={i} className="px-2 py-0.5 rounded bg-indigo-500/10 border border-indigo-500/20 text-[11px] font-medium text-indigo-300">
                          {wf}
                        </span>
                      ))}
                    </div>
                  </div>

                  {/* Risk Badge */}
                  <div className="flex-shrink-0">
                    <span className={`px-2.5 py-1 rounded text-xs font-bold ${
                      node.risk_level === 'CRITICAL' ? 'bg-rose-500/20 text-rose-400 border border-rose-500/30' :
                      node.risk_level === 'HIGH' ? 'bg-amber-500/20 text-amber-400 border border-amber-500/30' :
                      'bg-slate-800 text-slate-300'
                    }`}>
                      {node.risk_level} RISK
                    </span>
                  </div>

                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
