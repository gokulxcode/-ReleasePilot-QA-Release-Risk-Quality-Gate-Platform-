import React from 'react';
import {
  LayoutDashboard,
  Globe,
  GitBranch,
  Gauge,
  FileCheck2,
  PlayCircle,
  Activity,
  KeyRound,
  Flame,
  SearchCode,
  Bug,
  History,
  ShieldAlert,
  BarChart3,
  Terminal
} from 'lucide-react';

export type NavTab = 
  | 'overview'
  | 'targets'
  | 'releases'
  | 'risk'
  | 'test-cases'
  | 'test-runs'
  | 'api-monitor'
  | 'permissions'
  | 'failure-lab'
  | 'rca'
  | 'defects'
  | 'regression'
  | 'release-gate'
  | 'observability'
  | 'logs';

interface SidebarProps {
  activeTab: NavTab;
  setActiveTab: (tab: NavTab) => void;
  failedCount?: number;
  openDefectsCount?: number;
  activeChaosCount?: number;
}

export const Sidebar: React.FC<SidebarProps> = ({
  activeTab,
  setActiveTab,
  failedCount = 0,
  openDefectsCount = 0,
  activeChaosCount = 0
}) => {
  const navItems = [
    { id: 'overview', label: 'Overview', icon: <LayoutDashboard className="w-4 h-4" /> },
    { id: 'targets', label: 'Target Applications (URL)', icon: <Globe className="w-4 h-4" />, badge: 'BLACK-BOX', badgeColor: 'emerald' },
    { id: 'releases', label: 'Releases & Impact', icon: <GitBranch className="w-4 h-4" /> },
    { id: 'risk', label: 'Risk Analysis', icon: <Gauge className="w-4 h-4" /> },
    { id: 'test-cases', label: 'Test Cases (75+)', icon: <FileCheck2 className="w-4 h-4" /> },
    { id: 'test-runs', label: 'Test Runs', icon: <PlayCircle className="w-4 h-4" />, badge: failedCount > 0 ? `${failedCount} Fail` : undefined, badgeColor: 'rose' },
    { id: 'api-monitor', label: 'API Monitor & Contracts', icon: <Activity className="w-4 h-4" /> },
    { id: 'permissions', label: 'Permission Tests (RBAC)', icon: <KeyRound className="w-4 h-4" /> },
    { id: 'failure-lab', label: 'Failure Lab (Chaos)', icon: <Flame className="w-4 h-4" />, badge: activeChaosCount > 0 ? 'Active' : undefined, badgeColor: 'amber' },
    { id: 'rca', label: 'Root Cause Analysis', icon: <SearchCode className="w-4 h-4" /> },
    { id: 'defects', label: 'Defects', icon: <Bug className="w-4 h-4" />, badge: openDefectsCount > 0 ? `${openDefectsCount}` : undefined, badgeColor: 'rose' },
    { id: 'regression', label: 'Regression Engine', icon: <History className="w-4 h-4" /> },
    { id: 'release-gate', label: 'Release Gate', icon: <ShieldAlert className="w-4 h-4" />, badge: 'GATE', badgeColor: 'sky' },
    { id: 'observability', label: 'Observability & Trends', icon: <BarChart3 className="w-4 h-4" /> },
    { id: 'logs', label: 'Structured Logs', icon: <Terminal className="w-4 h-4" /> },
  ];

  return (
    <aside className="w-64 flex-shrink-0 border-r border-slate-800 bg-slate-950 p-4 flex flex-col justify-between overflow-y-auto">
      <div className="space-y-1">
        <div className="px-3 pb-2 text-[10px] font-bold uppercase tracking-wider text-slate-400">
          QA Cockpit Navigation
        </div>
        {navItems.map((item) => {
          const isActive = activeTab === item.id;
          return (
            <button
              key={item.id}
              onClick={() => setActiveTab(item.id as NavTab)}
              className={`w-full flex items-center justify-between px-3 py-2 text-xs font-semibold rounded-lg transition-all ${
                isActive
                  ? 'bg-sky-500/10 text-sky-400 border border-sky-500/30'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900/60'
              }`}
            >
              <div className="flex items-center gap-3">
                <span className={isActive ? 'text-sky-400' : 'text-slate-400'}>{item.icon}</span>
                <span>{item.label}</span>
              </div>
              {item.badge && (
                <span
                  className={`px-1.5 py-0.5 rounded text-[10px] font-extrabold ${
                    item.badgeColor === 'rose'
                      ? 'bg-rose-500/20 text-rose-400 border border-rose-500/30'
                      : item.badgeColor === 'amber'
                      ? 'bg-amber-500/20 text-amber-400 border border-amber-500/30 animate-pulse'
                      : item.badgeColor === 'emerald'
                      ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                      : 'bg-sky-500/20 text-sky-400 border border-sky-500/30'
                  }`}
                >
                  {item.badge}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {/* Target App Quick Jump Footer */}
      <div className="pt-4 border-t border-slate-800/80">
        <div className="p-3 rounded-lg bg-slate-900/80 border border-slate-800 text-[11px] text-slate-400">
          <p className="font-semibold text-slate-300">System Under Test:</p>
          <p className="text-slate-400 mt-0.5">WorkHub Collaboration App</p>
          <div className="mt-2 flex items-center gap-2 text-[10px] text-emerald-400 font-mono">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-ping" />
            <span>Target API Online (Port 8000)</span>
          </div>
        </div>
      </div>
    </aside>
  );
};
