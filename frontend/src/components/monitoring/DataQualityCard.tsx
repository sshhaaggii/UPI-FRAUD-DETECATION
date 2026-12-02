import React from 'react';
import { DataQualityTelemetry } from '../../types';
import { CheckCircle2, AlertTriangle, ShieldCheck, Database, Ban } from 'lucide-react';

interface DataQualityCardProps {
  telemetry: DataQualityTelemetry;
}

export const DataQualityCard: React.FC<DataQualityCardProps> = ({ telemetry }) => {
  return (
    <div className="bg-slate-800/60 border border-slate-700/60 rounded-xl p-5 shadow-sm">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between mb-4 pb-3 border-b border-slate-700/60 gap-2">
        <div>
          <h3 className="text-sm font-semibold text-white flex items-center gap-2">
            <Database className="w-4 h-4 text-emerald-400" />
            <span>Pre-Authorization Data Quality & Schema Integrity</span>
          </h3>
          <p className="text-xs text-slate-400">
            Real-time validation of incoming features prior to model evaluation
          </p>
        </div>

        <div className="flex items-center space-x-2">
          <span className="text-xs text-slate-400">Pass Rate:</span>
          <span className="px-2.5 py-0.5 rounded text-xs font-bold bg-emerald-500/20 text-emerald-300 border border-emerald-500/30">
            {telemetry.pass_rate_pct}% Clean
          </span>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
        {Object.entries(telemetry.categories).map(([key, cat], idx) => {
          const isPassed = cat.status === 'PASSED';
          const label = key
            .replace(/_/g, ' ')
            .replace(/\b\w/g, l => l.toUpperCase());

          return (
            <div
              key={idx}
              className={`p-3 rounded-lg border text-xs transition-colors ${
                isPassed
                  ? 'bg-slate-900/60 border-slate-800 text-slate-300'
                  : 'bg-amber-500/10 border-amber-500/30 text-amber-200'
              }`}
            >
              <div className="flex items-center justify-between mb-1">
                <span className="font-semibold text-white flex items-center gap-1.5">
                  {isPassed ? (
                    <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                  ) : (
                    <AlertTriangle className="w-3.5 h-3.5 text-amber-400 shrink-0" />
                  )}
                  <span>{label}</span>
                </span>
                <span className={`px-1.5 py-0.5 rounded text-[10px] font-mono font-bold ${
                  isPassed ? 'bg-slate-800 text-slate-400' : 'bg-amber-500/20 text-amber-300'
                }`}>
                  {cat.count} {isPassed ? 'Issues' : 'Failed'}
                </span>
              </div>
              <p className="text-[11px] text-slate-400 mt-1 leading-relaxed">
                {cat.description}
              </p>
            </div>
          );
        })}
      </div>

      <div className="mt-3 pt-3 border-t border-slate-700/50 flex flex-wrap items-center justify-between text-xs text-slate-400 gap-2">
        <span>Verified Records: <strong className="text-white font-mono">{telemetry.total_records_checked.toLocaleString()}</strong></span>
        <span>Clean: <strong className="text-emerald-400 font-mono">{telemetry.clean_records.toLocaleString()}</strong></span>
        <span>Anomalous: <strong className="text-amber-400 font-mono">{telemetry.failed_records}</strong></span>
      </div>
    </div>
  );
};
