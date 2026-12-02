import React from 'react';
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip } from 'recharts';
import { Activity, ShieldAlert, TrendingUp } from 'lucide-react';

interface VolumeAndFlaggedRateCardProps {
  volumeData: {
    total_recent_transactions: number;
    flagged_fraud_count: number;
    fraud_rate_pct: number;
    high_risk_volume_inr?: number;
    recent_trends: Array<{
      time_label: string;
      total_txns: number;
      flagged_txns: number;
      flagged_rate_pct: number;
    }>;
  };
}

export const VolumeAndFlaggedRateCard: React.FC<VolumeAndFlaggedRateCardProps> = ({ volumeData }) => {
  return (
    <div className="bg-slate-800/60 border border-slate-700/60 rounded-xl p-5 shadow-sm">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between mb-4 pb-3 border-b border-slate-700/60 gap-2">
        <div>
          <h3 className="text-sm font-semibold text-white flex items-center gap-2">
            <Activity className="w-4 h-4 text-indigo-400" />
            <span>Recent Transaction Volume & Flagged Rate</span>
          </h3>
          <p className="text-xs text-slate-400">Real-time throughput and anomaly detection rate</p>
        </div>

        <div className="flex items-center space-x-3 text-xs">
          <div className="px-2.5 py-1 bg-slate-900 rounded-lg border border-slate-700">
            <span className="text-slate-400">Total Volume: </span>
            <strong className="text-white font-mono">{volumeData.total_recent_transactions.toLocaleString()}</strong>
          </div>
          <div className="px-2.5 py-1 bg-slate-900 rounded-lg border border-rose-500/30">
            <span className="text-slate-400">Flagged: </span>
            <strong className="text-rose-400 font-mono">
              {volumeData.flagged_fraud_count} ({volumeData.fraud_rate_pct}%)
            </strong>
          </div>
        </div>
      </div>

      <div className="h-56 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={volumeData.recent_trends} margin={{ top: 10, right: 10, left: -10, bottom: 0 }}>
            <defs>
              <linearGradient id="volumeGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#6366f1" stopOpacity={0.4} />
                <stop offset="95%" stopColor="#6366f1" stopOpacity={0.0} />
              </linearGradient>
              <linearGradient id="flaggedGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#ef4444" stopOpacity={0.5} />
                <stop offset="95%" stopColor="#ef4444" stopOpacity={0.0} />
              </linearGradient>
            </defs>
            <XAxis dataKey="time_label" stroke="#64748b" fontSize={11} />
            <YAxis stroke="#64748b" fontSize={11} />
            <Tooltip
              contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '8px', fontSize: '12px' }}
            />
            <Area type="monotone" dataKey="total_txns" name="Total Ingested" stroke="#6366f1" fillOpacity={1} fill="url(#volumeGrad)" />
            <Area type="monotone" dataKey="flagged_txns" name="Flagged Fraud" stroke="#ef4444" fillOpacity={1} fill="url(#flaggedGrad)" />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      <div className="mt-3 text-[11px] text-slate-400 flex items-center justify-between">
        <span className="flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-full bg-indigo-500 inline-block"></span>
          <span>Ingested Traffic</span>
          <span className="w-2.5 h-2.5 rounded-full bg-rose-500 inline-block ml-3"></span>
          <span>Flagged Risk Anomaly</span>
        </span>
        <span className="font-mono text-slate-300">Target Operational SLA: &lt; 8.0% Flag Rate</span>
      </div>
    </div>
  );
};
