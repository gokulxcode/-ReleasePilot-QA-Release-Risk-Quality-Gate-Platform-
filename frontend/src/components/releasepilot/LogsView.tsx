import React, { useEffect, useState } from 'react';
import { Terminal, Search, Filter, RefreshCw, Layers } from 'lucide-react';
import { releasePilotApi } from '../../services/api';
import { LogEntry } from '../../types';

export const LogsView: React.FC = () => {
  const [logs, setLogs] = useState<LogEntry[]>([]);
  const [selectedLevel, setSelectedLevel] = useState<string>('ALL');
  const [reqIdFilter, setReqIdFilter] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadLogs();
  }, [selectedLevel]);

  const loadLogs = async () => {
    setLoading(true);
    try {
      const params: any = {};
      if (selectedLevel !== 'ALL') params.level = selectedLevel;
      if (reqIdFilter.trim()) params.request_id = reqIdFilter.trim();

      const res = await releasePilotApi.getLogs(params);
      setLogs(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const levels = ['ALL', 'INFO', 'WARN', 'ERROR', 'CRITICAL'];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white flex items-center gap-2">
            <Terminal className="w-5 h-5 text-sky-400" />
            Structured Application Logs & Traces
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Real-time audit log stream correlated by Request ID (<code className="text-sky-400 font-mono">REQ-YYYY-XXXXXX</code>) across all layers.
          </p>
        </div>

        <button
          onClick={loadLogs}
          disabled={loading}
          className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-white border border-slate-700"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          Refresh Logs
        </button>
      </div>

      {/* Filters Bar */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">Level:</span>
          {levels.map((lvl) => (
            <button
              key={lvl}
              onClick={() => setSelectedLevel(lvl)}
              className={`px-2.5 py-1 rounded text-xs font-bold transition-all ${
                selectedLevel === lvl
                  ? 'bg-sky-500 text-white'
                  : 'bg-slate-950 text-slate-400 hover:text-white border border-slate-800'
              }`}
            >
              {lvl}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-2">
          <div className="relative w-48 sm:w-64">
            <Search className="absolute left-3 top-2.5 w-3.5 h-3.5 text-slate-500" />
            <input
              type="text"
              value={reqIdFilter}
              onChange={(e) => setReqIdFilter(e.target.value)}
              placeholder="Filter by REQ-ID..."
              className="w-full pl-8 pr-3 py-1.5 rounded-lg bg-slate-950 border border-slate-800 text-xs text-white focus:outline-none focus:border-sky-500 font-mono"
            />
          </div>
          <button
            onClick={loadLogs}
            className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-bold text-white border border-slate-700"
          >
            Apply
          </button>
        </div>
      </div>

      {/* Terminal Log Stream */}
      <div className="bg-slate-950 border border-slate-800 rounded-2xl p-4 font-mono text-xs shadow-2xl overflow-x-auto max-h-[600px] overflow-y-auto divide-y divide-slate-900">
        {logs.map((log) => (
          <div key={log.id} className="py-2.5 flex items-start gap-3 hover:bg-slate-900/40 px-2 rounded transition-colors">
            <span className="text-[10px] text-slate-500 whitespace-nowrap">
              {log.timestamp ? new Date(log.timestamp).toLocaleTimeString() : '10:32:01'}
            </span>

            <span className={`px-1.5 py-0.5 rounded text-[9px] font-extrabold flex-shrink-0 ${
              log.level === 'CRITICAL' ? 'bg-rose-500/20 text-rose-400 border border-rose-500/30' :
              log.level === 'ERROR' ? 'bg-rose-500/10 text-rose-400' :
              log.level === 'WARN' ? 'bg-amber-500/10 text-amber-400' :
              'bg-emerald-500/10 text-emerald-400'
            }`}>
              {log.level}
            </span>

            <span className="text-[11px] font-bold text-sky-400 flex-shrink-0">{log.request_id}</span>
            <span className="text-[11px] text-slate-400 flex-shrink-0">{log.service} &rarr; {log.endpoint}:</span>
            <span className={`flex-1 break-all ${
              log.level === 'CRITICAL' || log.level === 'ERROR' ? 'text-rose-300 font-semibold' :
              log.level === 'WARN' ? 'text-amber-300' : 'text-slate-300'
            }`}>
              {log.message}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
};
