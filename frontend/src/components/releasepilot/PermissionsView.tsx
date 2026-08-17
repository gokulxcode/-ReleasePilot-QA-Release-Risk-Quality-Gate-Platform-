import React, { useEffect, useState } from 'react';
import { KeyRound, ShieldAlert, ShieldCheck, CheckCircle2, XCircle, RefreshCw, AlertOctagon } from 'lucide-react';
import { releasePilotApi } from '../../services/api';
import { StatusBadge } from '../common/StatusBadge';

export const PermissionsView: React.FC = () => {
  const [matrixData, setMatrixData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadMatrix();
  }, []);

  const loadMatrix = async () => {
    setLoading(true);
    try {
      const res = await releasePilotApi.getRbacMatrix();
      setMatrixData(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  if (!matrixData) {
    return <div className="p-8 text-center text-xs text-slate-500">Loading RBAC matrix...</div>;
  }

  const isVulnerable = matrixData.security_status === 'CRITICAL_VULNERABILITY';

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white flex items-center gap-2">
            <KeyRound className="w-5 h-5 text-sky-400" />
            Automated RBAC Permission Matrix Engine
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Exhaustive permission boundary validation across ADMIN, MANAGER, and EMPLOYEE role permutations.
          </p>
        </div>

        <button
          onClick={loadMatrix}
          disabled={loading}
          className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-white border border-slate-700"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          Rerun Matrix Probe
        </button>
      </div>

      {/* Security Status Banner */}
      <div className={`p-6 rounded-2xl border shadow-xl ${
        isVulnerable
          ? 'bg-gradient-to-r from-rose-950/40 to-slate-900 border-rose-500/30 shadow-rose-950/20'
          : 'bg-gradient-to-r from-emerald-950/40 to-slate-900 border-emerald-500/30 shadow-emerald-950/20'
      }`}>
        <div className="flex items-start gap-4">
          <div className={`p-3 rounded-xl ${isVulnerable ? 'bg-rose-500/20 text-rose-400' : 'bg-emerald-500/20 text-emerald-400'}`}>
            {isVulnerable ? <ShieldAlert className="w-7 h-7 animate-pulse" /> : <ShieldCheck className="w-7 h-7" />}
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-xs font-bold uppercase tracking-wider text-slate-400">Security Audit Matrix</span>
              <StatusBadge status={matrixData.security_status} size="sm" />
            </div>
            <h3 className="text-lg font-extrabold text-white mt-1">
              {isVulnerable ? 'CRITICAL SECURITY REGRESSION: RBAC PRIVILEGE LEAK' : 'Zero Authorization Leaks Detected'}
            </h3>
            <p className="text-xs text-slate-400 mt-1 max-w-2xl">
              {isVulnerable
                ? 'Non-administrative roles (EMPLOYEE & MANAGER) are bypassing role guard checks and accessing restricted user records with HTTP 200 OK. Quality Gate Decision: BLOCK RELEASE.'
                : '100% of tested permission boundaries correctly return HTTP 403 Forbidden for unauthorized caller tokens.'}
            </p>
          </div>
        </div>
      </div>

      {/* Matrix Table */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-xl">
        <div className="p-4 border-b border-slate-800 flex items-center justify-between">
          <h3 className="text-xs font-bold text-white uppercase tracking-wider">Role Access Boundary Matrix</h3>
          <span className="text-xs font-mono text-slate-400">
            {matrixData.passed_permutations} / {matrixData.total_role_permutations} Permutations Passed
          </span>
        </div>

        <table className="w-full text-left text-xs text-slate-300">
          <thead className="bg-slate-950/90 text-slate-400 uppercase text-[10px] font-bold tracking-wider border-b border-slate-800">
            <tr>
              <th className="p-3.5">Endpoint</th>
              <th className="p-3.5">Description</th>
              <th className="p-3.5 text-center">ADMIN (Role 1)</th>
              <th className="p-3.5 text-center">MANAGER (Role 2)</th>
              <th className="p-3.5 text-center">EMPLOYEE (Role 3)</th>
              <th className="p-3.5">Classification</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800">
            {matrixData.tests.map((t: any) => (
              <tr key={t.id} className="hover:bg-slate-800/40 transition-colors">
                <td className="p-3.5 font-mono font-bold text-white">
                  <span className="px-1.5 py-0.5 rounded text-[10px] font-mono bg-sky-500/10 text-sky-400 mr-2">{t.method}</span>
                  {t.endpoint}
                </td>
                <td className="p-3.5 text-slate-400 text-[11px]">{t.description}</td>
                
                {/* Admin Result */}
                <td className="p-3.5 text-center">
                  <span className="font-mono font-bold text-emerald-400 text-xs">
                    {t.admin_result.actual_status} (Expected: {t.admin_result.expected_status})
                  </span>
                </td>

                {/* Manager Result */}
                <td className="p-3.5 text-center">
                  <span className={`font-mono font-bold text-xs ${
                    t.manager_result.status === 'PASS' ? 'text-emerald-400' : 'text-rose-400'
                  }`}>
                    {t.manager_result.actual_status} (Expected: {t.manager_result.expected_status})
                  </span>
                </td>

                {/* Employee Result */}
                <td className="p-3.5 text-center">
                  <span className={`font-mono font-bold text-xs ${
                    t.employee_result.status === 'PASS' ? 'text-emerald-400' : 'text-rose-400'
                  }`}>
                    {t.employee_result.actual_status} (Expected: {t.employee_result.expected_status})
                  </span>
                </td>

                <td className="p-3.5">
                  <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                    t.overall_status === 'CRITICAL_FAIL'
                      ? 'bg-rose-500/20 text-rose-400 border border-rose-500/30'
                      : 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
                  }`}>
                    {t.classification}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
