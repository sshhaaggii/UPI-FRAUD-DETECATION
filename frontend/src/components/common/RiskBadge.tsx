import React from 'react';
import { RiskTier } from '../../types';

interface RiskBadgeProps {
  score?: number;
  tier: RiskTier;
  showScore?: boolean;
}

export const RiskBadge: React.FC<RiskBadgeProps> = ({ score, tier, showScore = false }) => {
  const configs: Record<RiskTier, { label: string; bg: string; text: string; border: string; pulse: boolean }> = {
    LOW: {
      label: 'Low Risk',
      bg: 'bg-emerald-500/15',
      text: 'text-emerald-400',
      border: 'border-emerald-500/30',
      pulse: false,
    },
    MEDIUM: {
      label: 'Medium Risk',
      bg: 'bg-amber-500/15',
      text: 'text-amber-400',
      border: 'border-amber-500/30',
      pulse: false,
    },
    HIGH: {
      label: 'High Risk',
      bg: 'bg-rose-500/20',
      text: 'text-rose-400',
      border: 'border-rose-500/40',
      pulse: false,
    },
    CRITICAL: {
      label: 'Critical Risk',
      bg: 'bg-red-950/80',
      text: 'text-red-300',
      border: 'border-red-600/70',
      pulse: true,
    },
  };

  const conf = configs[tier] || configs.LOW;

  return (
    <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold border ${conf.bg} ${conf.text} ${conf.border}`}>
      {conf.pulse && (
        <span className="relative flex h-2 w-2">
          <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75"></span>
          <span className="relative inline-flex rounded-full h-2 w-2 bg-red-500"></span>
        </span>
      )}
      {!conf.pulse && (
        <span className={`h-1.5 w-1.5 rounded-full ${conf.text.replace('text-', 'bg-')}`}></span>
      )}
      <span>{conf.label}</span>
      {showScore && score !== undefined && (
        <span className="opacity-80 font-mono text-[11px]">({score.toFixed(1)})</span>
      )}
    </span>
  );
};
