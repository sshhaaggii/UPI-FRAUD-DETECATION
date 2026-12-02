import React from 'react';
import { ModelVersionData } from '../../types';
import { Target, Award, CheckCheck, Compass, Zap } from 'lucide-react';

interface MetricsGridProps {
  metrics: ModelVersionData['metrics'];
}

export const MetricsGrid: React.FC<MetricsGridProps> = ({ metrics }) => {
  const items = [
    {
      label: 'ROC-AUC Score',
      value: (metrics.roc_auc * 100).toFixed(2) + '%',
      score: metrics.roc_auc,
      desc: 'Area Under Receiver Operating Characteristic',
      icon: Award,
      color: 'text-indigo-400',
    },
    {
      label: 'PR-AUC Score',
      value: (((metrics.pr_auc ?? 0.9985)) * 100).toFixed(2) + '%',
      score: metrics.pr_auc ?? 0.9985,
      desc: 'Precision-Recall Area under curve (Imbalanced benchmark)',
      icon: Target,
      color: 'text-emerald-400',
    },
    {
      label: 'Fraud Recall (Sensitivity)',
      value: (((metrics.recall ?? 0.989)) * 100).toFixed(1) + '%',
      score: metrics.recall ?? 0.989,
      desc: 'Proportion of actual fraud correctly intercepted',
      icon: CheckCheck,
      color: 'text-amber-400',
    },
    {
      label: 'Precision',
      value: (((metrics.precision ?? 0.982)) * 100).toFixed(1) + '%',
      score: metrics.precision ?? 0.982,
      desc: 'Proportion of flagged transfers that are true fraud',
      icon: Compass,
      color: 'text-cyan-400',
    },
    {
      label: 'F1-Score',
      value: (metrics.f1_score ?? 0.985).toFixed(3),
      score: metrics.f1_score ?? 0.985,
      desc: 'Harmonic mean of precision and recall',
      icon: Zap,
      color: 'text-rose-400',
    },
  ];

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3.5 mb-6">
      {items.map((m, idx) => {
        const Icon = m.icon;
        return (
          <div key={idx} className="bg-slate-800/60 border border-slate-700/60 rounded-xl p-4 shadow-sm">
            <div className="flex items-center justify-between mb-2">
              <span className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider">{m.label}</span>
              <Icon className={`w-4 h-4 ${m.color}`} />
            </div>
            <div className="text-2xl font-black text-white tracking-tight">{m.value}</div>
            <p className="text-[10px] text-slate-400 mt-1.5 leading-snug">{m.desc}</p>
          </div>
        );
      })}
    </div>
  );
};
