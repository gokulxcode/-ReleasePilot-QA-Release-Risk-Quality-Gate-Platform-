import React, { useState, useEffect } from 'react';
import { 
  LayoutDashboard, 
  FolderGit2, 
  CheckSquare, 
  Search, 
  CreditCard, 
  KeyRound, 
  LogOut, 
  User, 
  LogIn
} from 'lucide-react';
import { WorkHubLogin } from './WorkHubLogin';
import { WorkHubDashboard } from './WorkHubDashboard';
import { WorkHubProjects } from './WorkHubProjects';
import { WorkHubTasks } from './WorkHubTasks';
import { WorkHubSearch } from './WorkHubSearch';
import { WorkHubPayments } from './WorkHubPayments';
import { WorkHubAdmin } from './WorkHubAdmin';
import { workhubApi } from '../../services/api';
import { UserRole } from '../../types';

interface WorkHubAppProps {
  onNavigateToRca?: () => void;
  activeRole: UserRole;
  onSwitchRole: (role: UserRole) => void;
}

export const WorkHubApp: React.FC<WorkHubAppProps> = ({ onNavigateToRca, activeRole, onSwitchRole }) => {
  const [currentTab, setCurrentTab] = useState<string>('dashboard');
  const [currentUser, setCurrentUser] = useState<any>(null);
  const [token, setToken] = useState<string | null>(localStorage.getItem('workhub_token'));

  useEffect(() => {
    // If token exists, load me
    if (token) {
      workhubApi.getMe()
        .then(res => setCurrentUser(res.data))
        .catch(() => handleLogout());
    }
  }, [token]);

  const handleLoginSuccess = (user: any, newToken: string) => {
    setCurrentUser(user);
    setToken(newToken);
    setCurrentTab('dashboard');
  };

  const handleLogout = () => {
    localStorage.removeItem('workhub_token');
    localStorage.removeItem('workhub_user');
    setToken(null);
    setCurrentUser(null);
    setCurrentTab('login');
  };

  const subNavItems = [
    { id: 'dashboard', label: 'Dashboard', icon: <LayoutDashboard className="w-4 h-4" /> },
    { id: 'projects', label: 'Projects', icon: <FolderGit2 className="w-4 h-4" /> },
    { id: 'tasks', label: 'Tasks (Kanban)', icon: <CheckSquare className="w-4 h-4" /> },
    { id: 'search', label: 'Global Search', icon: <Search className="w-4 h-4" /> },
    { id: 'payments', label: 'Cart & Checkout', icon: <CreditCard className="w-4 h-4" /> },
    { id: 'admin', label: 'Admin Directory (RBAC)', icon: <KeyRound className="w-4 h-4" /> },
  ];

  return (
    <div className="flex-1 bg-slate-950 flex flex-col overflow-y-auto">
      {/* WorkHub Sub-Header */}
      <div className="border-b border-slate-800 bg-slate-900/60 px-6 py-3 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="p-1.5 rounded-lg bg-emerald-500/20 text-emerald-400 font-extrabold text-xs">
            TARGET APP
          </div>
          <div>
            <h2 className="text-sm font-bold text-white">WorkHub Enterprise Collaboration Suite</h2>
            <p className="text-[11px] text-slate-400">Application Under Test (REST APIs & RBAC Enforced)</p>
          </div>
        </div>

        {currentUser ? (
          <div className="flex items-center gap-3">
            <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-800 text-xs">
              <User className="w-3.5 h-3.5 text-slate-400" />
              <span className="font-bold text-white">{currentUser.full_name}</span>
              <span className="px-1.5 py-0.5 rounded text-[10px] font-extrabold bg-emerald-500/20 text-emerald-400">
                {currentUser.role}
              </span>
            </div>
            <button
              onClick={handleLogout}
              className="p-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-400 hover:text-white transition-all"
              title="Sign Out"
            >
              <LogOut className="w-3.5 h-3.5" />
            </button>
          </div>
        ) : (
          <button
            onClick={() => setCurrentTab('login')}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold"
          >
            <LogIn className="w-3.5 h-3.5" />
            Sign In
          </button>
        )}
      </div>

      {/* Sub Navigation Tabs */}
      {currentUser && (
        <div className="border-b border-slate-800/80 bg-slate-950 px-6 flex gap-2 overflow-x-auto">
          {subNavItems.map(item => (
            <button
              key={item.id}
              onClick={() => setCurrentTab(item.id)}
              className={`flex items-center gap-2 px-4 py-3 text-xs font-bold border-b-2 transition-all whitespace-nowrap ${
                currentTab === item.id
                  ? 'border-emerald-500 text-emerald-400 bg-emerald-500/5'
                  : 'border-transparent text-slate-400 hover:text-slate-200'
              }`}
            >
              {item.icon}
              <span>{item.label}</span>
            </button>
          ))}
        </div>
      )}

      {/* Main Content Area */}
      <div className="p-6 max-w-7xl w-full mx-auto flex-1">
        {!currentUser || currentTab === 'login' ? (
          <WorkHubLogin onLoginSuccess={handleLoginSuccess} />
        ) : currentTab === 'dashboard' ? (
          <WorkHubDashboard user={currentUser} onNavigate={setCurrentTab} />
        ) : currentTab === 'projects' ? (
          <WorkHubProjects user={currentUser} />
        ) : currentTab === 'tasks' ? (
          <WorkHubTasks user={currentUser} />
        ) : currentTab === 'search' ? (
          <WorkHubSearch />
        ) : currentTab === 'payments' ? (
          <WorkHubPayments />
        ) : currentTab === 'admin' ? (
          <WorkHubAdmin user={currentUser} onNavigateToRca={onNavigateToRca} />
        ) : null}
      </div>
    </div>
  );
};
