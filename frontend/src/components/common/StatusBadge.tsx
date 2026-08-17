import React from 'react';
import { CheckCircle2, XCircle, AlertTriangle, Clock, ShieldCheck, ShieldAlert, ShieldX } from 'lucide-react';

interface StatusBadgeProps {
  status: string;
  size?: 'sm' | 'md' | 'lg';
  showIcon?: boolean;
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status, size = 'md', showIcon = true }) => {
  const norm = (status || '').toUpperCase();

  let bg = 'bg-slate-800 text-slate-300 border-slate-700';
  let icon = <Clock className="w-3.5 h-3.5" />;

  if (norm === 'PASS' || norm === 'PASSED' || norm === 'SAFE' || norm === 'SAFE TO SHIP' || norm === 'SHIP' || norm === 'CLOSED' || norm === 'FIXED' || norm === 'ACTIVE') {
    bg = 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30';
    icon = <CheckCircle2 className="w-3.5 h-3.5" />;
  } else if (norm === 'FAIL' || norm === 'FAILED' || norm === 'BLOCKED' || norm === 'RELEASE BLOCKED' || norm === 'BLOCK' || norm === 'CRITICAL' || norm === 'CRITICAL_FAIL' || norm === 'CRITICAL_VULNERABILITY') {
    bg = 'bg-rose-500/10 text-rose-400 border-rose-500/30';
    icon = <XCircle className="w-3.5 h-3.5" />;
  } else if (norm === 'CONDITIONAL' || norm === 'CONDITIONAL APPROVAL' || norm === 'WARNING' || norm === 'HIGH' || norm === 'MEDIUM' || norm === 'OPEN' || norm === 'IN_PROGRESS' || norm === 'REGRESSION_DETECTED') {
    bg = 'bg-amber-500/10 text-amber-400 border-amber-500/30';
    icon = <AlertTriangle className="w-3.5 h-3.5" />;
  } else if (norm === 'LOW') {
    bg = 'bg-sky-500/10 text-sky-400 border-sky-500/30';
    icon = <CheckCircle2 className="w-3.5 h-3.5" />;
  }

  const sizeClass = size === 'sm' ? 'text-xs px-2 py-0.5' : size === 'lg' ? 'text-sm px-3 py-1.5 font-semibold' : 'text-xs px-2.5 py-1 font-medium';

  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full border ${bg} ${sizeClass} tracking-wide`}>
      {showIcon && icon}
      <span>{status}</span>
    </span>
  );
};
