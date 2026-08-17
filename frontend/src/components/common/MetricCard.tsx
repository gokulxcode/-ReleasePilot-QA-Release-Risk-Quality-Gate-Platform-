import React from 'react';

interface MetricCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  icon: React.ReactNode;
  trend?: {
    value: string;
    isPositive: boolean;
  };
  highlightColor?: 'default' | 'danger' | 'warning' | 'success' | 'info';
  onClick?: () => void;
}

export const MetricCard: React.FC<MetricCardProps> = ({
  title,
  value,
  subtitle,
  icon,
  trend,
  highlightColor = 'default',
  onClick
}) => {
  let borderGlow = 'border-slate-800 hover:border-slate-700';
  let iconBg = 'bg-slate-800 text-slate-300';

  if (highlightColor === 'danger') {
    borderGlow = 'border-rose-500/30 hover:border-rose-500/50 bg-rose-950/10';
    iconBg = 'bg-rose-500/20 text-rose-400';
  } else if (highlightColor === 'warning') {
    borderGlow = 'border-amber-500/30 hover:border-amber-500/50 bg-amber-950/10';
    iconBg = 'bg-amber-500/20 text-amber-400';
  } else if (highlightColor === 'success') {
    borderGlow = 'border-emerald-500/30 hover:border-emerald-500/50 bg-emerald-950/10';
    iconBg = 'bg-emerald-500/20 text-emerald-400';
  } else if (highlightColor === 'info') {
    borderGlow = 'border-sky-500/30 hover:border-sky-500/50 bg-sky-950/10';
    iconBg = 'bg-sky-500/20 text-sky-400';
  }

  return (
    <div
      onClick={onClick}
      className={`relative p-5 rounded-xl border bg-slate-900/60 backdrop-blur-sm transition-all duration-200 ${borderGlow} ${
        onClick ? 'cursor-pointer' : ''
      }`}
    >
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">{title}</p>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-2xl lg:text-3xl font-extrabold tracking-tight text-white">{value}</span>
            {trend && (
              <span className={`text-xs font-semibold ${trend.isPositive ? 'text-emerald-400' : 'text-rose-400'}`}>
                {trend.value}
              </span>
            )}
          </div>
          {subtitle && <p className="mt-1 text-xs text-slate-500">{subtitle}</p>}
        </div>
        <div className={`p-3 rounded-lg ${iconBg}`}>{icon}</div>
      </div>
    </div>
  );
};
