import React from 'react';
import { 
  Shield, 
  Sparkles, 
  Layers, 
  Zap, 
  Flame, 
  CheckCircle2, 
  AlertOctagon, 
  ExternalLink,
  UserCheck
} from 'lucide-react';
import { Release, UserRole } from '../../types';

interface NavbarProps {
  currentApp: 'releasepilot' | 'workhub';
  setCurrentApp: (app: 'releasepilot' | 'workhub') => void;
  releases: Release[];
  selectedReleaseId: number;
  setSelectedReleaseId: (id: number) => void;
  onOpenInterviewDemo: () => void;
  activeChaosCount: number;
  activeRole: UserRole;
  onSwitchRole: (role: UserRole) => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  currentApp,
  setCurrentApp,
  releases,
  selectedReleaseId,
  setSelectedReleaseId,
  onOpenInterviewDemo,
  activeChaosCount,
  activeRole,
  onSwitchRole
}) => {
  const currentRelease = releases.find(r => r.id === selectedReleaseId) || releases[0];

  return (
    <header className="sticky top-0 z-40 w-full border-b border-slate-800 bg-slate-950/80 backdrop-blur-md">
      <div className="flex h-16 items-center justify-between px-4 sm:px-6 lg:px-8">
        
        {/* Left: Brand & App Switcher */}
        <div className="flex items-center gap-6">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-gradient-to-tr from-sky-600 to-cyan-400 text-white shadow-lg shadow-sky-500/20">
              <Shield className="h-5 w-5" />
            </div>
            <div>
              <span className="text-base font-extrabold tracking-tight text-white">ReleasePilot</span>
              <span className="ml-2 rounded bg-sky-500/10 px-1.5 py-0.5 text-[10px] font-bold text-sky-400 border border-sky-500/20">
                QA GATE v2.4
              </span>
            </div>
          </div>

          {/* App Switcher Tabs */}
          <div className="hidden md:flex items-center rounded-lg bg-slate-900 p-1 border border-slate-800">
            <button
              onClick={() => setCurrentApp('releasepilot')}
              className={`flex items-center gap-2 px-3 py-1.5 text-xs font-semibold rounded-md transition-all ${
                currentApp === 'releasepilot'
                  ? 'bg-sky-500 text-white shadow-sm'
                  : 'text-slate-400 hover:text-white hover:bg-slate-800'
              }`}
            >
              <Shield className="w-3.5 h-3.5" />
              ReleasePilot (QA Platform)
            </button>
            <button
              onClick={() => setCurrentApp('workhub')}
              className={`flex items-center gap-2 px-3 py-1.5 text-xs font-semibold rounded-md transition-all ${
                currentApp === 'workhub'
                  ? 'bg-emerald-600 text-white shadow-sm'
                  : 'text-slate-400 hover:text-white hover:bg-slate-800'
              }`}
            >
              <Layers className="w-3.5 h-3.5" />
              WorkHub (Target App)
            </button>
          </div>
        </div>

        {/* Right: Actions, Release Selector, Interview Tour Button */}
        <div className="flex items-center gap-3 sm:gap-4">
          
          {/* Release Version Selector */}
          <div className="flex items-center gap-2 bg-slate-900 border border-slate-800 rounded-lg px-2.5 py-1">
            <span className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider hidden sm:inline">Release:</span>
            <select
              value={selectedReleaseId}
              onChange={(e) => setSelectedReleaseId(Number(e.target.value))}
              className="bg-transparent text-xs font-bold text-white focus:outline-none cursor-pointer"
            >
              {releases.map((rel) => (
                <option key={rel.id} value={rel.id} className="bg-slate-900 text-white">
                  {rel.version} ({rel.decision === 'BLOCK' ? '❌ BLOCKED' : '✅ SAFE'})
                </option>
              ))}
            </select>
          </div>

          {/* Chaos Indicator Pill */}
          <div 
            onClick={() => setCurrentApp('releasepilot')}
            className={`hidden sm:flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold border cursor-pointer ${
              activeChaosCount > 0
                ? 'bg-rose-500/10 text-rose-400 border-rose-500/30 animate-pulse'
                : 'bg-slate-900 text-slate-400 border-slate-800'
            }`}
          >
            <Flame className={`w-3.5 h-3.5 ${activeChaosCount > 0 ? 'text-rose-400' : 'text-slate-500'}`} />
            <span>{activeChaosCount > 0 ? `${activeChaosCount} Chaos Active` : 'Chaos Idle'}</span>
          </div>

          {/* Quick Role Switcher */}
          <div className="flex items-center gap-1.5 bg-slate-900 border border-slate-800 rounded-lg px-2 py-1">
            <UserCheck className="w-3.5 h-3.5 text-sky-400" />
            <select
              value={activeRole}
              onChange={(e) => onSwitchRole(e.target.value as UserRole)}
              className="bg-transparent text-xs font-semibold text-sky-300 focus:outline-none cursor-pointer"
            >
              <option value="ADMIN" className="bg-slate-900 text-white">Role: ADMIN</option>
              <option value="MANAGER" className="bg-slate-900 text-white">Role: MANAGER</option>
              <option value="EMPLOYEE" className="bg-slate-900 text-white">Role: EMPLOYEE</option>
            </select>
          </div>

          {/* PRIMARY: Interview Guided Demo Button */}
          <button
            onClick={onOpenInterviewDemo}
            className="flex items-center gap-2 px-3.5 py-1.5 rounded-lg bg-gradient-to-r from-sky-500 to-indigo-600 hover:from-sky-400 hover:to-indigo-500 text-white text-xs font-bold shadow-lg shadow-sky-500/25 transition-all transform hover:scale-[1.02] active:scale-[0.98]"
          >
            <Sparkles className="w-3.5 h-3.5 animate-spin" style={{ animationDuration: '4s' }} />
            <span>Interview Demo</span>
          </button>
        </div>

      </div>
    </header>
  );
};
