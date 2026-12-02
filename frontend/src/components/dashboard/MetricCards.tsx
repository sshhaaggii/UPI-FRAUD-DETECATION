import React from 'react';
import { OverviewMetrics } from '../../types';
import { Activity, ShieldAlert, Clock, IndianRupee, TrendingUp, AlertTriangle } from 'lucide-react';

interface MetricCardsProps {
  metrics: OverviewMetrics;
}

export const MetricCards: React.FC<MetricCardsProps> = ({ metrics }) => {
  const cards = [
    {
      title: 'Total Transactions',
      value: metrics.total_transactions.toLocaleString(),
      subtext: `₹${(metrics.total_volume / 100000).toFixed(1)}L processed`,
      icon: Activity,
      iconBg: 'bg-indigo-500/15 text-indigo-400 border-indigo-500/30',
    },
    {
      title: 'Flagged High-Risk',
      value: metrics.flagged_fraud_count.toLocaleString(),
      subtext: `${metrics.fraud_rate_pct.toFixed(1)}% anomaly rate`,
      icon: ShieldAlert,
      iconBg: 'bg-rose-500/15 text-rose-400 border-rose-500/30',
    },
    {
      title: 'Review Queue Pending',
      value: metrics.review_queue_count.toString(),
      subtext: 'Requires analyst review',
      icon: Clock,
      iconBg: 'bg-amber-500/15 text-amber-400 border-amber-500/30',
    },
    {
      title: 'Average Risk Score',
      value: `${metrics.avg_risk_score.toFixed(1)} / 100`,
      subtext: `AUC ROC: ${metrics.model_accuracy_auc.toFixed(3)}`,
      icon: TrendingUp,
      iconBg: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
    },
  ];

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
      {cards.map((card, idx) => {
        const Icon = card.icon;
        return (
          <div
            key={idx}
            className="bg-slate-800/60 border border-slate-700/60 rounded-xl p-4 sm:p-5 shadow-sm hover:border-slate-600/70 transition-all"
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-slate-400 uppercase tracking-wider">{card.title}</span>
              <div className={`p-2 rounded-lg border ${card.iconBg}`}>
                <Icon className="w-4 h-4" />
              </div>
            </div>
            <div className="mt-3">
              <div className="text-2xl font-bold text-white tracking-tight">{card.value}</div>
              <p className="text-xs text-slate-400 mt-1">{card.subtext}</p>
            </div>
          </div>
        );
      })}
    </div>
  );
};
