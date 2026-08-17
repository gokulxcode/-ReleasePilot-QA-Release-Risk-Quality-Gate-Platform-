import React, { useEffect, useState } from 'react';
import { Activity, ShieldCheck, ShieldAlert, AlertTriangle, CheckCircle2, RefreshCw, FileCode, Layers } from 'lucide-react';
import { releasePilotApi } from '../../services/api';
import { StatusBadge } from '../common/StatusBadge';

export const ApiMonitorView: React.FC = () => {
  const [endpoints, setEndpoints] = useState<any[]>([]);
  const [contractDiff, setContractDiff] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    setLoading(true);
    try {
      const [epRes, ctRes] = await Promise.all([
        releasePilotApi.getApiEndpoints(),
        releasePilotApi.getContractValidation()
      ]);
      setEndpoints(epRes.data);
      setContractDiff(ctRes.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white flex items-center gap-2">
            <Activity className="w-5 h-5 text-sky-400" />
            API Monitor & Consumer Contract Sentinel
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Continuous endpoint health, HTTP status validation, and OpenAPI schema contract compatibility.
          </p>
        </div>

        <button
          onClick={loadData}
          disabled={loading}
          className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-white border border-slate-700"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          Refresh Probes
        </button>
      </div>

      {/* Contract Regression Sentinel Card */}
      {contractDiff && (
        <div className={`p-6 rounded-2xl border shadow-xl ${
          contractDiff.status === 'REGRESSION_DETECTED'
            ? 'bg-rose-950/20 border-rose-500/30'
            : 'bg-emerald-950/20 border-emerald-500/30'
        }`}>
          <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 pb-4 border-b border-slate-800">
            <div className="flex items-start gap-3">
              <div className={`p-2.5 rounded-xl ${contractDiff.status === 'REGRESSION_DETECTED' ? 'bg-rose-500/20 text-rose-400' : 'bg-emerald-500/20 text-emerald-400'}`}>
                {contractDiff.status === 'REGRESSION_DETECTED' ? <ShieldAlert className="w-6 h-6 animate-pulse" /> : <ShieldCheck className="w-6 h-6" />}
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-xs font-mono font-bold text-white">{contractDiff.endpoint}</span>
                  <StatusBadge status={contractDiff.status} size="sm" />
                </div>
                <h3 className="text-base font-bold text-white mt-0.5">
                  {contractDiff.status === 'REGRESSION_DETECTED'
                    ? 'API CONTRACT REGRESSION DETECTED'
                    : 'API Consumer Contract Verified'}
                </h3>
              </div>
            </div>

            {contractDiff.status === 'REGRESSION_DETECTED' && (
              <div className="flex items-center gap-2">
                <span className="px-2.5 py-1 rounded text-xs font-bold bg-rose-500/20 text-rose-400 border border-rose-500/30">
                  Severity: {contractDiff.severity}
                </span>
              </div>
            )}
          </div>

          {/* Schema Diff Comparison */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-4">
            <div className="p-4 rounded-xl bg-slate-950 border border-slate-800">
              <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-2 block flex items-center gap-1.5">
                <FileCode className="w-3.5 h-3.5 text-emerald-400" />
                Expected Contract Schema (Spec v2.3)
              </span>
              <pre className="text-[11px] font-mono text-emerald-300 overflow-x-auto">
                {JSON.stringify(contractDiff.expected_schema, null, 2)}
              </pre>
            </div>

            <div className="p-4 rounded-xl bg-slate-950 border border-slate-800">
              <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-2 block flex items-center gap-1.5">
                <FileCode className="w-3.5 h-3.5 text-rose-400" />
                Actual Serialized API Response (Staging)
              </span>
              <pre className={`text-[11px] font-mono overflow-x-auto ${
                contractDiff.status === 'REGRESSION_DETECTED' ? 'text-rose-300' : 'text-slate-300'
              }`}>
                {JSON.stringify(contractDiff.actual_schema, null, 2)}
              </pre>
            </div>
          </div>
        </div>
      )}

      {/* Endpoints Health Table */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-xl">
        <div className="p-4 border-b border-slate-800 flex items-center justify-between">
          <h3 className="text-xs font-bold text-white uppercase tracking-wider">Monitored REST API Probes</h3>
          <span className="text-xs font-mono text-slate-400">{endpoints.length} Endpoints</span>
        </div>

        <table className="w-full text-left text-xs text-slate-300">
          <thead className="bg-slate-950/90 text-slate-400 uppercase text-[10px] font-bold tracking-wider border-b border-slate-800">
            <tr>
              <th className="p-3.5">Method / Endpoint</th>
              <th className="p-3.5">Description</th>
              <th className="p-3.5">Expected Status</th>
              <th className="p-3.5">Actual Status</th>
              <th className="p-3.5">Latency</th>
              <th className="p-3.5">Schema Status</th>
              <th className="p-3.5">Result</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800">
            {endpoints.map((ep) => (
              <tr key={ep.id} className="hover:bg-slate-800/40 transition-colors">
                <td className="p-3.5">
                  <div className="flex items-center gap-2">
                    <span className={`px-1.5 py-0.5 rounded text-[10px] font-mono font-extrabold ${
                      ep.method === 'POST' ? 'bg-indigo-500/20 text-indigo-400' :
                      ep.method === 'GET' ? 'bg-sky-500/20 text-sky-400' :
                      'bg-rose-500/20 text-rose-400'
                    }`}>
                      {ep.method}
                    </span>
                    <span className="font-mono font-bold text-white">{ep.endpoint}</span>
                  </div>
                </td>
                <td className="p-3.5 text-slate-400 text-[11px]">{ep.description}</td>
                <td className="p-3.5 font-mono text-emerald-400 font-bold">{ep.expected_status}</td>
                <td className="p-3.5">
                  <span className={`font-mono font-bold ${
                    ep.actual_status === ep.expected_status ? 'text-emerald-400' : 'text-rose-400'
                  }`}>
                    {ep.actual_status}
                  </span>
                </td>
                <td className="p-3.5 font-mono text-slate-400">{ep.response_time_ms} ms</td>
                <td className="p-3.5">
                  <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                    ep.schema_status === 'MISMATCH' ? 'bg-rose-500/20 text-rose-400 border border-rose-500/30' :
                    'bg-slate-950 text-slate-300 border border-slate-800'
                  }`}>
                    {ep.schema_status}
                  </span>
                </td>
                <td className="p-3.5">
                  <StatusBadge status={ep.result} size="sm" />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
