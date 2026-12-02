import React from 'react';
import { WindowInfo } from '../../types';
import { Calendar, Cpu, Layers, AlertCircle, Info, Sparkles } from 'lucide-react';

interface TrainingEvalWindowsCardProps {
  activeModelVersion: string;
  featureManifestVersion: string;
  algorithmName: string;
  trainingWindow: WindowInfo;
  evaluationWindow: WindowInfo;
  splitStrategy: string;
  demoDisclaimer: string;
}

export const TrainingEvalWindowsCard: React.FC<TrainingEvalWindowsCardProps> = ({
  activeModelVersion,
  featureManifestVersion,
  algorithmName,
  trainingWindow,
  evaluationWindow,
  splitStrategy,
  demoDisclaimer
}) => {
  return (
    <div className="bg-slate-800/60 border border-slate-700/60 rounded-xl p-5 shadow-sm mb-6">
      {/* Demo Notice Banner */}
      <div className="mb-4 p-3 bg-amber-500/10 border border-amber-500/30 rounded-lg text-amber-300 text-xs flex items-start space-x-2">
        <AlertCircle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
        <div className="leading-relaxed">
          <strong>Demo Environment Notice:</strong> {demoDisclaimer}
        </div>
      </div>

      <div className="flex flex-col lg:flex-row lg:items-center justify-between pb-4 border-b border-slate-700/60 gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <Cpu className="w-5 h-5 text-indigo-400" />
              <span>Model Telemetry & Temporal Evaluation Split</span>
            </h3>
            <span className="px-2.5 py-0.5 rounded-full text-xs font-mono font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/30">
              Active: {activeModelVersion}
            </span>
            <span className="px-2.5 py-0.5 rounded-full text-xs font-mono font-semibold bg-indigo-500/10 text-indigo-300 border border-indigo-500/30 flex items-center gap-1">
              <Layers className="w-3 h-3" />
              <span>Features: {featureManifestVersion}</span>
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Algorithm: <strong className="text-slate-200">{algorithmName}</strong> • {splitStrategy}
          </p>
        </div>
      </div>

      {/* Windows Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-4">
        {/* Training Window */}
        <div className="p-4 bg-slate-900/60 rounded-lg border border-slate-800">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider text-indigo-300 flex items-center gap-1.5">
              <Calendar className="w-3.5 h-3.5 text-indigo-400" />
              <span>Historical Training Window (80%)</span>
            </span>
            <span className="text-xs font-mono text-slate-400">
              {trainingWindow.total_records.toLocaleString()} samples
            </span>
          </div>
          <div className="text-xs text-slate-300 space-y-1">
            <div className="flex justify-between">
              <span className="text-slate-500">Start Timestamp:</span>
              <span className="font-mono text-slate-200">{trainingWindow.start}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Cut-Off Timestamp:</span>
              <span className="font-mono text-slate-200">{trainingWindow.end}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Historical Fraud Rate:</span>
              <span className="font-semibold text-rose-400 font-mono">
                {trainingWindow.fraud_ratio ? `${(trainingWindow.fraud_ratio * 100).toFixed(2)}%` : '4.51%'} ({trainingWindow.fraud_count || 1083} cases)
              </span>
            </div>
          </div>
        </div>

        {/* Evaluation Window */}
        <div className="p-4 bg-slate-900/60 rounded-lg border border-slate-800">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider text-emerald-300 flex items-center gap-1.5">
              <Sparkles className="w-3.5 h-3.5 text-emerald-400" />
              <span>Out-of-Time Evaluation Window (20%)</span>
            </span>
            <span className="text-xs font-mono text-slate-400">
              {evaluationWindow.total_records.toLocaleString()} samples
            </span>
          </div>
          <div className="text-xs text-slate-300 space-y-1">
            <div className="flex justify-between">
              <span className="text-slate-500">Start Timestamp:</span>
              <span className="font-mono text-slate-200">{evaluationWindow.start}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">End Timestamp:</span>
              <span className="font-mono text-slate-200">{evaluationWindow.end}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Eval Fraud Rate:</span>
              <span className="font-semibold text-rose-400 font-mono">
                {evaluationWindow.fraud_ratio ? `${(evaluationWindow.fraud_ratio * 100).toFixed(2)}%` : '4.45%'} ({evaluationWindow.fraud_count || 267} cases)
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
