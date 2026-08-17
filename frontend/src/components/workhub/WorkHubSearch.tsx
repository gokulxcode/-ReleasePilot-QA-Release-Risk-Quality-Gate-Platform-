import React, { useState } from 'react';
import { Search, Clock, AlertTriangle, CheckCircle2, FolderGit2, CheckSquare, MessageSquare, User } from 'lucide-react';
import { workhubApi } from '../../services/api';

export const WorkHubSearch: React.FC = () => {
  const [query, setQuery] = useState('deployment');
  const [results, setResults] = useState<any[]>([]);
  const [latency, setLatency] = useState<number | null>(null);
  const [loading, setLoading] = useState(false);
  const [searched, setSearched] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const handleSearch = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!query.trim()) return;

    setLoading(true);
    setErrorMsg(null);
    setSearched(true);

    try {
      const res = await workhubApi.search(query.trim());
      setResults(res.data.results || []);
      setLatency(res.data.latency_ms);
    } catch (err: any) {
      const detail = err.response?.data?.detail;
      const msg = typeof detail === 'object' ? `${detail.code}: ${detail.message}` : (err.response?.data?.message || err.message);
      setErrorMsg(msg);
      setResults([]);
      setLatency(null);
    } finally {
      setLoading(false);
    }
  };

  const isSlaBreached = latency !== null && latency > 500;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white flex items-center gap-2">
          <Search className="w-5 h-5 text-emerald-400" />
          Enterprise Global Search
        </h2>
        <p className="text-xs text-slate-400 mt-0.5">
          Real-time cross-entity search with performance SLA tracking (SLA Threshold: 500ms)
        </p>
      </div>

      {/* Search Input Bar */}
      <form onSubmit={handleSearch} className="flex gap-2">
        <div className="relative flex-1">
          <Search className="absolute left-3.5 top-3.5 w-4 h-4 text-slate-500" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search projects, tasks, comments, users (e.g. 'deployment', 'Apollo')..."
            className="w-full pl-10 pr-4 py-3 rounded-xl bg-slate-900 border border-slate-800 text-sm text-white focus:outline-none focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500"
          />
        </div>
        <button
          type="submit"
          disabled={loading}
          className="px-6 py-3 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-xs font-bold text-white transition-all shadow-md shadow-emerald-600/20 disabled:opacity-50 flex items-center gap-2"
        >
          {loading ? 'Searching...' : 'Search'}
        </button>
      </form>

      {/* SLA & Performance Badge Bar */}
      {latency !== null && (
        <div className={`p-4 rounded-xl border flex items-center justify-between transition-all ${
          isSlaBreached
            ? 'bg-rose-500/10 border-rose-500/30 text-rose-400'
            : 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400'
        }`}>
          <div className="flex items-center gap-2.5">
            {isSlaBreached ? <AlertTriangle className="w-5 h-5 animate-pulse" /> : <CheckCircle2 className="w-5 h-5" />}
            <div>
              <span className="text-xs font-bold uppercase tracking-wider">
                {isSlaBreached ? 'PERFORMANCE REGRESSION (SLA BREACH)' : 'SEARCH SLA SATISFIED'}
              </span>
              <p className="text-[11px] opacity-80 mt-0.5">
                {isSlaBreached
                  ? `Response latency of ${latency}ms exceeds SLA threshold of 500ms (+${Math.round(((latency - 300) / 300) * 100)}% increase).`
                  : `Response returned cleanly in ${latency}ms within staging latency budget.`}
              </p>
            </div>
          </div>
          <div className="text-right">
            <span className="text-xs font-mono font-extrabold">{latency} ms</span>
            <p className="text-[10px] font-mono opacity-70">Target: &lt;500ms</p>
          </div>
        </div>
      )}

      {errorMsg && (
        <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-400 text-xs font-semibold">
          {errorMsg}
        </div>
      )}

      {/* Results List */}
      <div className="space-y-3">
        {searched && results.length === 0 && !loading && (
          <div className="p-8 text-center bg-slate-900/50 border border-slate-800 rounded-xl">
            <p className="text-xs text-slate-400">No matching records found for "{query}".</p>
          </div>
        )}

        {results.map((res, idx) => (
          <div key={idx} className="p-4 rounded-xl bg-slate-900 border border-slate-800 hover:border-slate-700 transition-all flex items-start gap-3">
            <div className="p-2.5 rounded-lg bg-slate-800 text-slate-300">
              {res.type === 'PROJECT' && <FolderGit2 className="w-4 h-4 text-emerald-400" />}
              {res.type === 'TASK' && <CheckSquare className="w-4 h-4 text-sky-400" />}
              {res.type === 'COMMENT' && <MessageSquare className="w-4 h-4 text-amber-400" />}
              {res.type === 'USER' && <User className="w-4 h-4 text-indigo-400" />}
            </div>
            <div className="flex-1">
              <div className="flex items-center gap-2">
                <span className="text-xs font-bold text-white">{res.title}</span>
                <span className="px-1.5 py-0.5 rounded text-[9px] font-bold bg-slate-800 text-slate-400 uppercase">
                  {res.type}
                </span>
              </div>
              <p className="text-xs text-slate-400 mt-1">{res.description}</p>
              <div className="mt-2 flex items-center gap-4 text-[10px] text-slate-500">
                <span>Owner: {res.owner}</span>
                <span>Timestamp: {res.timestamp ? new Date(res.timestamp).toLocaleString() : 'N/A'}</span>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
