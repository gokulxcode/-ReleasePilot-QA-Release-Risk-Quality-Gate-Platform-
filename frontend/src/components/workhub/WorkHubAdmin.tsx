import React, { useEffect, useState } from 'react';
import { KeyRound, ShieldAlert, ShieldCheck, Users, RefreshCw, ExternalLink } from 'lucide-react';
import { workhubApi } from '../../services/api';

interface WorkHubAdminProps {
  user: any;
  onNavigateToRca?: () => void;
}

export const WorkHubAdmin: React.FC<WorkHubAdminProps> = ({ user, onNavigateToRca }) => {
  const [usersList, setUsersList] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [statusCode, setStatusCode] = useState<number | null>(null);
  const [errorDetail, setErrorDetail] = useState<any>(null);
  const [leakDetected, setLeakDetected] = useState(false);

  useEffect(() => {
    fetchAdminUsers();
  }, [user]);

  const fetchAdminUsers = async () => {
    setLoading(true);
    setStatusCode(null);
    setErrorDetail(null);
    setLeakDetected(false);

    try {
      const res = await workhubApi.getAdminUsers();
      setUsersList(res.data);
      setStatusCode(200);
      if (user?.role !== 'ADMIN') {
        // Leaked! Non-admin got 200 OK!
        setLeakDetected(true);
      }
    } catch (err: any) {
      setStatusCode(err.response?.status || 500);
      setErrorDetail(err.response?.data?.detail || err.response?.data || { message: err.message });
      setUsersList([]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white flex items-center gap-2">
            <KeyRound className="w-5 h-5 text-emerald-400" />
            Administrative User Directory (RBAC Boundary)
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Restricted Endpoint: <code className="text-sky-400">GET /api/admin/users</code> (Strictly requires ADMIN role)
          </p>
        </div>
        <button
          onClick={fetchAdminUsers}
          disabled={loading}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-white border border-slate-700 transition-all"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          Retry RBAC Probe
        </button>
      </div>

      {/* Security Status Banner */}
      {statusCode === 403 && (
        <div className="p-4 rounded-xl bg-emerald-500/10 border border-emerald-500/30 flex items-start gap-3 text-emerald-400">
          <ShieldCheck className="w-5 h-5 flex-shrink-0 mt-0.5" />
          <div>
            <span className="text-xs font-bold uppercase tracking-wider">RBAC SECURITY GUARD ENFORCED (HTTP 403)</span>
            <p className="text-xs mt-0.5">
              Access denied for current user role <strong>{user?.role}</strong> as expected. System security boundaries intact.
            </p>
          </div>
        </div>
      )}

      {leakDetected && (
        <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-rose-400">
          <div className="flex items-start gap-3">
            <ShieldAlert className="w-6 h-6 flex-shrink-0 animate-pulse mt-0.5" />
            <div>
              <span className="text-xs font-extrabold uppercase tracking-wider">
                CRITICAL SECURITY REGRESSION: RBAC BOUNDARY LEAK DETECTED (HTTP 200)
              </span>
              <p className="text-xs mt-0.5">
                Role <strong>{user?.role}</strong> was permitted to access restricted administrative user directory!
              </p>
            </div>
          </div>
          {onNavigateToRca && (
            <button
              onClick={onNavigateToRca}
              className="flex-shrink-0 px-3.5 py-1.5 rounded-lg bg-rose-600 hover:bg-rose-500 text-white text-xs font-bold shadow-md shadow-rose-600/25 flex items-center gap-1.5"
            >
              <ExternalLink className="w-3.5 h-3.5" />
              View RCA & Trace REQ-182
            </button>
          )}
        </div>
      )}

      {/* Users Table */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-xl">
        <div className="p-4 border-b border-slate-800 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Users className="w-4 h-4 text-slate-400" />
            <h3 className="text-xs font-bold text-white uppercase tracking-wider">System User Directory</h3>
          </div>
          <span className="text-xs font-mono text-slate-400">
            HTTP Status: <strong className={statusCode === 200 ? (leakDetected ? 'text-rose-400' : 'text-emerald-400') : 'text-amber-400'}>{statusCode || 'Pending'}</strong>
          </span>
        </div>

        {usersList.length > 0 ? (
          <table className="w-full text-left text-xs text-slate-300">
            <thead className="bg-slate-950/80 text-slate-400 uppercase text-[10px] font-bold tracking-wider border-b border-slate-800">
              <tr>
                <th className="p-3.5">ID</th>
                <th className="p-3.5">User Name</th>
                <th className="p-3.5">Email</th>
                <th className="p-3.5">Assigned Role</th>
                <th className="p-3.5">Department</th>
                <th className="p-3.5">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800">
              {usersList.map((u) => (
                <tr key={u.id} className="hover:bg-slate-800/40 transition-colors">
                  <td className="p-3.5 font-mono text-slate-500">#{u.id}</td>
                  <td className="p-3.5 font-bold text-white">{u.full_name}</td>
                  <td className="p-3.5 font-mono text-slate-400">{u.email}</td>
                  <td className="p-3.5">
                    <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                      u.role === 'ADMIN' ? 'bg-rose-500/20 text-rose-400 border border-rose-500/30' :
                      u.role === 'MANAGER' ? 'bg-amber-500/20 text-amber-400 border border-amber-500/30' :
                      'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                    }`}>
                      {u.role}
                    </span>
                  </td>
                  <td className="p-3.5 text-slate-400">{u.department}</td>
                  <td className="p-3.5">
                    <span className="text-emerald-400 font-semibold">Active</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <div className="p-8 text-center text-xs text-slate-500">
            {errorDetail ? (
              <div>
                <p className="text-rose-400 font-semibold mb-2">Access Forbidden</p>
                <pre className="inline-block p-3 rounded-lg bg-slate-950 text-[11px] font-mono text-slate-400 border border-slate-800 max-w-lg text-left">
                  {JSON.stringify(errorDetail, null, 2)}
                </pre>
              </div>
            ) : (
              'No user data accessible.'
            )}
          </div>
        )}
      </div>
    </div>
  );
};
