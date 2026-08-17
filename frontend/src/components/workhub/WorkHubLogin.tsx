import React, { useState } from 'react';
import { Lock, Mail, Shield, ArrowRight, UserCheck } from 'lucide-react';
import { workhubApi } from '../../services/api';
import { UserRole } from '../../types';

interface WorkHubLoginProps {
  onLoginSuccess: (user: any, token: string) => void;
}

export const WorkHubLogin: React.FC<WorkHubLoginProps> = ({ onLoginSuccess }) => {
  const [email, setEmail] = useState('admin@workhub.com');
  const [password, setPassword] = useState('admin123');
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [lastResponse, setLastResponse] = useState<any>(null);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setErrorMsg(null);
    setLastResponse(null);

    try {
      const res = await workhubApi.login(email, password);
      setLastResponse(res.data);
      localStorage.setItem('workhub_token', res.data.access_token);
      localStorage.setItem('workhub_user', JSON.stringify(res.data.user));
      onLoginSuccess(res.data.user, res.data.access_token);
    } catch (err: any) {
      const detail = err.response?.data?.detail;
      const msg = typeof detail === 'object' ? `${detail.code}: ${detail.message}` : (err.response?.data?.message || err.message);
      setErrorMsg(msg);
      setLastResponse(err.response?.data || { error: err.message });
    } finally {
      setLoading(false);
    }
  };

  const fillCredentials = (roleEmail: string, rolePass: string) => {
    setEmail(roleEmail);
    setPassword(rolePass);
  };

  return (
    <div className="max-w-2xl mx-auto py-8">
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-8 shadow-2xl">
        <div className="text-center mb-8">
          <div className="inline-flex p-3 rounded-xl bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 mb-3">
            <Shield className="w-6 h-6" />
          </div>
          <h2 className="text-2xl font-bold text-white">WorkHub Enterprise Sign-In</h2>
          <p className="text-xs text-slate-400 mt-1">Target Application Under Test — Role-Based Access Control</p>
        </div>

        {/* Demo Quick-Fill Buttons */}
        <div className="mb-6 p-4 rounded-xl bg-slate-950/80 border border-slate-800">
          <p className="text-[11px] font-bold uppercase tracking-wider text-slate-400 mb-2.5 flex items-center gap-1.5">
            <UserCheck className="w-3.5 h-3.5 text-sky-400" />
            Quick Demo Credentials (Click to autofill):
          </p>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
            <button
              type="button"
              onClick={() => fillCredentials('admin@workhub.com', 'admin123')}
              className="p-2.5 rounded-lg border border-slate-700 bg-slate-900/90 hover:bg-slate-800 text-left transition-all"
            >
              <div className="text-xs font-bold text-white">Admin Role</div>
              <div className="text-[10px] text-slate-400 font-mono">admin@workhub.com</div>
              <div className="text-[10px] text-sky-400 font-mono">admin123</div>
            </button>
            <button
              type="button"
              onClick={() => fillCredentials('manager@workhub.com', 'manager123')}
              className="p-2.5 rounded-lg border border-slate-700 bg-slate-900/90 hover:bg-slate-800 text-left transition-all"
            >
              <div className="text-xs font-bold text-white">Manager Role</div>
              <div className="text-[10px] text-slate-400 font-mono">manager@workhub.com</div>
              <div className="text-[10px] text-amber-400 font-mono">manager123</div>
            </button>
            <button
              type="button"
              onClick={() => fillCredentials('employee@workhub.com', 'employee123')}
              className="p-2.5 rounded-lg border border-slate-700 bg-slate-900/90 hover:bg-slate-800 text-left transition-all"
            >
              <div className="text-xs font-bold text-white">Employee Role</div>
              <div className="text-[10px] text-slate-400 font-mono">employee@workhub.com</div>
              <div className="text-[10px] text-emerald-400 font-mono">employee123</div>
            </button>
          </div>
        </div>

        <form onSubmit={handleLogin} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-300 mb-1">Email Address</label>
            <div className="relative">
              <Mail className="absolute left-3 top-3 w-4 h-4 text-slate-500" />
              <input
                type="text"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="user@workhub.com"
                className="w-full pl-9 pr-4 py-2.5 rounded-lg bg-slate-950 border border-slate-800 text-sm text-white focus:outline-none focus:border-sky-500 focus:ring-1 focus:ring-sky-500"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-300 mb-1">Password</label>
            <div className="relative">
              <Lock className="absolute left-3 top-3 w-4 h-4 text-slate-500" />
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full pl-9 pr-4 py-2.5 rounded-lg bg-slate-950 border border-slate-800 text-sm text-white focus:outline-none focus:border-sky-500 focus:ring-1 focus:ring-sky-500"
              />
            </div>
          </div>

          {errorMsg && (
            <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-400 text-xs font-medium">
              {errorMsg}
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full flex items-center justify-center gap-2 py-3 rounded-lg bg-emerald-600 hover:bg-emerald-500 font-bold text-white text-sm transition-all shadow-lg shadow-emerald-600/20 disabled:opacity-50"
          >
            {loading ? 'Authenticating...' : 'Sign In to WorkHub'}
            <ArrowRight className="w-4 h-4" />
          </button>
        </form>

        {/* API Response Telemetry Box */}
        {lastResponse && (
          <div className="mt-6 pt-4 border-t border-slate-800">
            <p className="text-[11px] font-mono text-slate-400 mb-1 font-semibold">Backend API Response Inspector:</p>
            <pre className="p-3 rounded-lg bg-slate-950 text-[11px] font-mono text-slate-300 overflow-x-auto border border-slate-800 max-h-40">
              {JSON.stringify(lastResponse, null, 2)}
            </pre>
          </div>
        )}
      </div>
    </div>
  );
};
