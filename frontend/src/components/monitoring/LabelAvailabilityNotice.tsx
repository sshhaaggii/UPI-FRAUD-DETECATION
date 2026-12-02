import React from 'react';
import { LiveLabelStatusInfo, ValidationMetricsInfo } from '../../types';
import { AlertCircle, CheckCircle2, XCircle, Info, Lock } from 'lucide-react';

interface LabelAvailabilityNoticeProps {
  liveStatus: LiveLabelStatusInfo;
  validationMetrics: ValidationMetricsInfo;
}

export const LabelAvailabilityNotice: React.FC<LabelAvailabilityNoticeProps> = ({
  liveStatus,
  validationMetrics
}) => {
  return (
    <div className="bg-slate-800/60 border border-slate-700/60 rounded-xl p-5 shadow-sm mb-6">
      <div className="flex items-center justify-between mb-4 pb-3 border-b border-slate-700/60">
        <div>
          <h3 className="text-sm font-semibold text-white flex items-center gap-2">
            <Info className="w-4 h-4 text-indigo-400" />
            <span>Label Availability & Supervised Metric Governance</span>
          </h3>
          <p className="text-xs text-slate-400">
            Strict separation between offline labeled validation benchmarks and unlabelled real-time streams
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {/* Offline Validation Set (Labels Available) */}
        <div className="p-4 bg-emerald-500/10 border border-emerald-500/30 rounded-lg">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-bold text-emerald-300 flex items-center gap-1.5">
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
              <span>Offline Historical Validation Split</span>
            </span>
            <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-500/20 text-emerald-300 border border-emerald-500/30">
              LABELED GROUND TRUTH AVAILABLE
            </span>
          </div>
          <p className="text-xs text-emerald-200/90 leading-relaxed mb-3">
            Supervised metrics (<strong>Precision</strong>: {(validationMetrics.precision * 100).toFixed(1)}%,{' '}
            <strong>Recall</strong>: {(validationMetrics.recall * 100).toFixed(1)}%,{' '}
            <strong>PR-AUC</strong>: {(validationMetrics.pr_auc * 100).toFixed(2)}%) are verified against the {validationMetrics.evaluated_on}.
          </p>
          <div className="text-[11px] text-emerald-400 font-mono">
            Ground-truth source: {validationMetrics.label_source}
          </div>
        </div>

        {/* Live Production Stream (Labels Missing / Incomplete) */}
        <div className="p-4 bg-amber-500/10 border border-amber-500/30 rounded-lg">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-bold text-amber-300 flex items-center gap-1.5">
              <AlertCircle className="w-4 h-4 text-amber-400" />
              <span>Live In-Flight Inferences</span>
            </span>
            <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-500/20 text-amber-300 border border-amber-500/30">
              LABELS PENDING SETTLEMENT
            </span>
          </div>
          <p className="text-xs text-amber-200/90 leading-relaxed mb-2">
            {liveStatus.unavailability_explanation}
          </p>
          <div className="text-[11px] text-amber-300/80 font-mono">
            <strong>Unavailable for Live Transactions:</strong> {liveStatus.unavailable_metrics.join(', ')}
          </div>
        </div>
      </div>
    </div>
  );
};
