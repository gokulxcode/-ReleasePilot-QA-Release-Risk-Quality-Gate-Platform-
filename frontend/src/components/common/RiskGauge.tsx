import React from 'react';

interface RiskGaugeProps {
  score: number; // 0 - 100
  size?: 'sm' | 'md' | 'lg';
}

export const RiskGauge: React.FC<RiskGaugeProps> = ({ score, size = 'md' }) => {
  const clamped = Math.max(0, Math.min(100, score));

  let color = '#10b981'; // green
  let level = 'LOW';
  let bgGradient = 'from-emerald-500/20 to-transparent';

  if (clamped > 80) {
    color = '#f43f5e'; // red
    level = 'CRITICAL';
    bgGradient = 'from-rose-500/20 to-transparent';
  } else if (clamped > 60) {
    color = '#f97316'; // orange
    level = 'HIGH';
    bgGradient = 'from-orange-500/20 to-transparent';
  } else if (clamped > 30) {
    color = '#f59e0b'; // amber
    level = 'MEDIUM';
    bgGradient = 'from-amber-500/20 to-transparent';
  }

  const dimension = size === 'sm' ? 80 : size === 'lg' ? 160 : 120;
  const strokeWidth = size === 'sm' ? 6 : size === 'lg' ? 12 : 10;
  const radius = (dimension - strokeWidth) / 2;
  const circumference = radius * 2 * Math.PI;
  const strokeDashoffset = circumference - (clamped / 100) * circumference;

  return (
    <div className="flex flex-col items-center justify-center">
      <div className={`relative flex items-center justify-center p-2 rounded-full bg-gradient-to-b ${bgGradient}`}>
        <svg width={dimension} height={dimension} className="transform -rotate-90">
          <circle
            cx={dimension / 2}
            cy={dimension / 2}
            r={radius}
            stroke="rgba(51, 65, 85, 0.4)"
            strokeWidth={strokeWidth}
            fill="transparent"
          />
          <circle
            cx={dimension / 2}
            cy={dimension / 2}
            r={radius}
            stroke={color}
            strokeWidth={strokeWidth}
            strokeDasharray={circumference}
            strokeDashoffset={strokeDashoffset}
            strokeLinecap="round"
            fill="transparent"
            className="transition-all duration-1000 ease-out"
          />
        </svg>
        <div className="absolute flex flex-col items-center justify-center text-center">
          <span className={`${size === 'sm' ? 'text-lg' : size === 'lg' ? 'text-4xl' : 'text-2xl'} font-bold tracking-tight text-white`}>
            {clamped}
          </span>
          <span className={`${size === 'sm' ? 'text-[9px]' : 'text-[11px]'} font-semibold uppercase tracking-wider text-slate-400`}>
            / 100
          </span>
        </div>
      </div>
      <div className="mt-2 flex items-center gap-1.5">
        <span className="w-2 h-2 rounded-full" style={{ backgroundColor: color }} />
        <span className="text-xs font-bold uppercase tracking-wider" style={{ color }}>
          {level} RISK
        </span>
      </div>
    </div>
  );
};
