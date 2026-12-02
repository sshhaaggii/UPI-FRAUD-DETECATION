import React from 'react';
import { ModelVersionData } from '../../types';
import { Cpu, CheckCircle2, Database, Calendar, Tag } from 'lucide-react';

interface ModelOverviewProps {
  modelData: ModelVersionData;
  onRetrain?: () => void;
  isRetraining?: boolean;
}

export const ModelOverview: React.FC<ModelOverviewProps> = ({
  modelData,
  onRetrain,
  isRetraining = false,
}) => {
  return (
    <div className="bg-slate-800/60 border border-slate-700/60 rounded-xl p-5 shadow-sm mb-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-4 mb-4 border-b border-slate-700/60 gap-3">
        <div className="flex items-center gap-3">
          <div className="p-3 rounded-xl bg-indigo-500/15 border border-indigo-500/30 text-indigo-400">
            <Cpu className="w-6 h-6" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-base font-bold text-white font-mono">{modelData.version_tag}</h2>
              <span className="bg-emerald-500/15 text-emerald-400 border border-emerald-500/30 text-[10px] font-bold px-2 py-0.5 rounded-full flex items-center gap-1">
                <CheckCircle2 className="w-3 h-3" /> ACTIVE PRODUCTION
              </span>
            </div>
            <p className="text-xs text-slate-300 font-medium mt-0.5">{modelData.algorithm_name}</p>
          </div>
        </div>

        <div>
          {onRetrain && (
            <button
              onClick={onRetrain}
              disabled={isRetraining}
              className="px-3.5 py-2 text-xs font-semibold rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white disabled:opacity-50 transition-colors shadow-sm"
            >
              {isRetraining ? 'Retraining in Background...' : 'Trigger Model Retrain'}
            </button>
          )}
        </div>
      </div>

      <p className="text-xs text-slate-400 leading-relaxed mb-4">
        {modelData.description}
      </p>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
        <div className="bg-slate-900/60 p-3 rounded-lg border border-slate-800">
          <span className="text-slate-400 flex items-center gap-1 mb-1">
            <Database className="w-3.5 h-3.5 text-indigo-400" />
            <span>Training Dataset</span>
          </span>
          <span className="text-white font-bold">{modelData.training_dataset_size.toLocaleString()} samples</span>
        </div>

        <div className="bg-slate-900/60 p-3 rounded-lg border border-slate-800">
          <span className="text-slate-400 flex items-center gap-1 mb-1">
            <Tag className="w-3.5 h-3.5 text-amber-400" />
            <span>Class Imbalance</span>
          </span>
          <span className="text-white font-bold">{(modelData.fraud_ratio * 100).toFixed(1)}% Fraud Prevalence</span>
        </div>

        <div className="bg-slate-900/60 p-3 rounded-lg border border-slate-800">
          <span className="text-slate-400 flex items-center gap-1 mb-1">
            <Calendar className="w-3.5 h-3.5 text-emerald-400" />
            <span>Registered At</span>
          </span>
          <span className="text-white font-mono text-[11px]">{new Date(modelData.created_at).toLocaleDateString()}</span>
        </div>

        <div className="bg-slate-900/60 p-3 rounded-lg border border-slate-800">
          <span className="text-slate-400 mb-1 block">Inference Target</span>
          <span className="text-emerald-400 font-mono font-bold text-[11px]">&lt; 15ms Latency</span>
        </div>
      </div>
    </div>
  );
};
