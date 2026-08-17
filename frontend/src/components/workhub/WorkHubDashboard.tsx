import React, { useEffect, useState } from 'react';
import { FolderGit2, CheckSquare, Bell, Clock, AlertTriangle, ShieldCheck } from 'lucide-react';
import { workhubApi } from '../../services/api';
import { MetricCard } from '../common/MetricCard';

interface WorkHubDashboardProps {
  user: any;
  onNavigate: (tab: string) => void;
}

export const WorkHubDashboard: React.FC<WorkHubDashboardProps> = ({ user, onNavigate }) => {
  const [summary, setSummary] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [contractError, setContractError] = useState<string | null>(null);

  useEffect(() => {
    loadSummary();
  }, []);

  const loadSummary = async () => {
    setLoading(true);
    setContractError(null);
    try {
      const res = await workhubApi.getDashboardSummary();
      setSummary(res.data);
      // Contract Schema Check: UI consumer strictly expects 'userId'
      if (!('userId' in res.data) && 'id' in res.data) {
        setContractError("API CONTRACT MISMATCH: Expected key 'userId' but received mutated key 'id'!");
      }
    } catch (err) {
      console.error("Failed to load dashboard summary", err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Welcome Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 p-6 rounded-2xl bg-gradient-to-r from-emerald-950/40 via-slate-900 to-slate-900 border border-emerald-500/20">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-extrabold text-white">Welcome back, {user?.full_name || 'Engineer'}</h1>
            <span className="px-2 py-0.5 rounded text-xs font-bold bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
              Role: {user?.role || 'EMPLOYEE'}
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-1">Enterprise Workspace & QA Target Application under test</p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => onNavigate('tasks')}
            className="px-4 py-2 text-xs font-bold rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white transition-all shadow-md shadow-emerald-600/20"
          >
            + New Task
          </button>
          <button
            onClick={() => onNavigate('search')}
            className="px-4 py-2 text-xs font-bold rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 transition-all border border-slate-700"
          >
            Search Everything
          </button>
        </div>
      </div>

      {/* Contract Alert if Chaos is Active */}
      {contractError && (
        <div className="p-4 rounded-xl bg-amber-500/10 border border-amber-500/30 flex items-start gap-3 text-amber-400">
          <AlertTriangle className="w-5 h-5 flex-shrink-0 mt-0.5" />
          <div>
            <p className="text-xs font-bold uppercase tracking-wider">Frontend Contract Anomaly Detected</p>
            <p className="text-xs mt-0.5">{contractError}</p>
            <p className="text-[11px] text-amber-400/80 mt-1">
              ReleasePilot Contract Sentinel is flagging this breaking change on the QA Dashboard.
            </p>
          </div>
        </div>
      )}

      {/* KPI Metrics Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard
          title="Total Projects"
          value={summary?.total_projects ?? 3}
          subtitle="Active initiatives"
          icon={<FolderGit2 className="w-5 h-5" />}
          highlightColor="info"
          onClick={() => onNavigate('projects')}
        />
        <MetricCard
          title="Open Tasks"
          value={summary?.open_tasks ?? 3}
          subtitle="Requires attention"
          icon={<CheckSquare className="w-5 h-5" />}
          highlightColor="warning"
          onClick={() => onNavigate('tasks')}
        />
        <MetricCard
          title="Completed Tasks"
          value={summary?.completed_tasks ?? 1}
          subtitle="Delivered this sprint"
          icon={<ShieldCheck className="w-5 h-5" />}
          highlightColor="success"
          onClick={() => onNavigate('tasks')}
        />
        <MetricCard
          title="Notifications"
          value={summary?.unread_notifications ?? 2}
          subtitle="Unread alerts"
          icon={<Bell className="w-5 h-5" />}
          highlightColor="default"
        />
      </div>

      {/* Recent Activity List */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <Clock className="w-4 h-4 text-slate-400" />
            <h3 className="text-sm font-bold text-white uppercase tracking-wider">Recent Task Activity</h3>
          </div>
          <button onClick={() => onNavigate('tasks')} className="text-xs font-semibold text-sky-400 hover:underline">
            View All Tasks &rarr;
          </button>
        </div>

        <div className="divide-y divide-slate-800">
          {(summary?.recent_activity || []).map((item: any) => (
            <div key={item.id} className="py-3 flex items-center justify-between">
              <div>
                <p className="text-xs font-bold text-white">{item.title}</p>
                <p className="text-[11px] text-slate-500 mt-0.5">Task ID #{item.id}</p>
              </div>
              <div className="flex items-center gap-2">
                <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                  item.priority === 'CRITICAL' ? 'bg-rose-500/20 text-rose-400 border border-rose-500/30' :
                  item.priority === 'HIGH' ? 'bg-amber-500/20 text-amber-400 border border-amber-500/30' :
                  'bg-slate-800 text-slate-400'
                }`}>
                  {item.priority}
                </span>
                <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                  item.status === 'DONE' ? 'bg-emerald-500/20 text-emerald-400' : 'bg-sky-500/20 text-sky-400'
                }`}>
                  {item.status}
                </span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
