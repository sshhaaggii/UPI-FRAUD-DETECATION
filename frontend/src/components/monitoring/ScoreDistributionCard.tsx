import React from 'react';
import { ScoreDistributionItem } from '../../types';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, Cell } from 'recharts';
import { BarChart2 } from 'lucide-react';

interface ScoreDistributionCardProps {
  distribution: ScoreDistributionItem[];
}

export const ScoreDistributionCard: React.FC<ScoreDistributionCardProps> = ({ distribution }) => {
  const getTierColor = (tier: string) => {
    switch (tier.toUpperCase()) {
      case 'LOW':
        return '#10b981'; // emerald
      case 'MEDIUM':
        return '#f59e0b'; // amber
      case 'HIGH':
        return '#f97316'; // orange
      case 'CRITICAL':
        return '#ef4444'; // rose
      default:
        return '#6366f1';
    }
  };

  return (
    <div className="bg-slate-800/60 border border-slate-700/60 rounded-xl p-5 shadow-sm">
      <div className="flex items-center justify-between mb-4 pb-3 border-b border-slate-700/60">
        <div>
          <h3 className="text-sm font-semibold text-white flex items-center gap-2">
            <BarChart2 className="w-4 h-4 text-indigo-400" />
            <span>Score Distribution Across Risk Bands</span>
          </h3>
          <p className="text-xs text-slate-400">Standardized 0 - 100 risk score tier population</p>
        </div>
      </div>

      <div className="h-56 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={distribution} margin={{ top: 10, right: 10, left: -10, bottom: 0 }}>
            <XAxis dataKey="range_label" stroke="#64748b" fontSize={11} />
            <YAxis stroke="#64748b" fontSize={11} tickFormatter={(val) => `${val}`} />
            <Tooltip
              contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '8px', fontSize: '12px' }}
              formatter={(val: number, name: string, props: any) => [
                `${val} txns (${props.payload.percentage}%)`,
                'Population'
              ]}
            />
            <Bar dataKey="count" radius={[4, 4, 0, 0]}>
              {distribution.map((entry, index) => (
                <Cell key={`cell-${index}`} fill={getTierColor(entry.tier)} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 mt-3 pt-3 border-t border-slate-700/50 text-center">
        {distribution.map((item, idx) => (
          <div key={idx} className="p-2 bg-slate-900/60 rounded-lg border border-slate-800">
            <div className="text-[11px] text-slate-400 font-medium">{item.tier}</div>
            <div className="text-sm font-bold text-white mt-0.5">{item.count}</div>
            <div className="text-[10px] text-slate-500">{item.percentage}%</div>
          </div>
        ))}
      </div>
    </div>
  );
};
