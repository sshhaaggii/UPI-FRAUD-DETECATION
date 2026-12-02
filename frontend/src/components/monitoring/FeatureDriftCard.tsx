import React from 'react';
import { FeatureDriftItem } from '../../types';
import { TrendingUp, TrendingDown, Minus, CheckCircle, AlertTriangle, GitCompare } from 'lucide-react';

interface FeatureDriftCardProps {
  driftItems: FeatureDriftItem[];
}

export const FeatureDriftCard: React.FC<FeatureDriftCardProps> = ({ driftItems }) => {
  const getDriftBadge = (status: string) => {
    switch (status) {
      case 'STABLE':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-semibold bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
            <CheckCircle className="w-3 h-3 text-emerald-400" />
            <span>Stable</span>
          </span>
        );
      case 'MODERATE_DRIFT':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-semibold bg-amber-500/15 text-amber-300 border border-amber-500/30">
            <AlertTriangle className="w-3 h-3 text-amber-400" />
            <span>Moderate Shift</span>
          </span>
        );
      case 'HIGH_DRIFT':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-semibold bg-rose-500/15 text-rose-300 border border-rose-500/30">
            <AlertTriangle className="w-3 h-3 text-rose-400" />
            <span>High Drift</span>
          </span>
        );
      default:
        return null;
    }
  };

  const getDirectionIcon = (direction: string) => {
    if (direction === 'INCREASED') return <TrendingUp className="w-3.5 h-3.5 text-amber-400" />;
    if (direction === 'DECREASED') return <TrendingDown className="w-3.5 h-3.5 text-sky-400" />;
    return <Minus className="w-3.5 h-3.5 text-slate-500" />;
  };

  return (
    <div className="bg-slate-800/60 border border-slate-700/60 rounded-xl p-5 shadow-sm mb-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between mb-4 pb-3 border-b border-slate-700/60 gap-2">
        <div>
          <h3 className="text-sm font-semibold text-white flex items-center gap-2">
            <GitCompare className="w-4 h-4 text-indigo-400" />
            <span>Behavioral Feature Drift Indicators</span>
          </h3>
          <p className="text-xs text-slate-400">
            Comparison of recent production inferences against training baseline distributions (Z-shift statistic)
          </p>
        </div>

        <div className="text-xs text-slate-400">
          Threshold: <span className="text-emerald-400 font-mono">Z &lt; 0.20 (Stable)</span> | <span className="text-amber-400 font-mono">0.20 - 0.50 (Moderate)</span>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs text-slate-300">
          <thead className="bg-slate-900/40 text-slate-400 uppercase tracking-wider text-[11px]">
            <tr>
              <th className="py-2.5 px-3">Behavioral Feature</th>
              <th className="py-2.5 px-3 text-right">Training Baseline (μ ± σ)</th>
              <th className="py-2.5 px-3 text-right">Recent Inferences (μ)</th>
              <th className="py-2.5 px-3 text-center">Direction</th>
              <th className="py-2.5 px-3 text-center">Z-Statistic Shift</th>
              <th className="py-2.5 px-3 text-center">Drift Assessment</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-700/40">
            {driftItems.map((item, idx) => (
              <tr key={idx} className="hover:bg-slate-700/30 transition-colors">
                <td className="py-2.5 px-3 font-mono font-medium text-white">
                  {item.feature}
                </td>
                <td className="py-2.5 px-3 text-right font-mono text-slate-400">
                  {item.baseline_mean.toFixed(2)} ± {item.baseline_std.toFixed(2)}
                </td>
                <td className="py-2.5 px-3 text-right font-mono font-semibold text-slate-200">
                  {item.recent_mean.toFixed(2)}
                </td>
                <td className="py-2.5 px-3 text-center">
                  <div className="flex items-center justify-center gap-1 text-[11px] text-slate-400">
                    {getDirectionIcon(item.direction)}
                    <span>{item.direction}</span>
                  </div>
                </td>
                <td className="py-2.5 px-3 text-center font-mono font-semibold text-indigo-300">
                  Δ {item.z_shift.toFixed(3)} σ
                </td>
                <td className="py-2.5 px-3 text-center">
                  {getDriftBadge(item.drift_status)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
