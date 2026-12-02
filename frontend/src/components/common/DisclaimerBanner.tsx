import React from 'react';
import { Info, AlertTriangle } from 'lucide-react';

export const DisclaimerBanner: React.FC = () => {
  return (
    <div className="bg-slate-800/80 border border-slate-700/80 rounded-xl p-3.5 sm:p-4 mb-6 text-sm text-slate-300 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 shadow-sm">
      <div className="flex items-start gap-3">
        <div className="p-1.5 rounded-lg bg-indigo-500/10 text-indigo-400 border border-indigo-500/20 shrink-0 mt-0.5 sm:mt-0">
          <Info className="w-4 h-4" />
        </div>
        <div>
          <p className="font-semibold text-white text-xs sm:text-sm">
            Academic Research & Demo Environment
          </p>
          <p className="text-xs text-slate-400 mt-0.5">
            Operating exclusively on <strong className="text-slate-300">synthetic, anonymized UPI transaction data</strong>. Risk scores reflect statistical pattern anomalies and heuristic indicators; a high score does <em>not</em> prove fraudulent intent. No live payment execution or real customer accounts are involved.
          </p>
        </div>
      </div>
      <div className="self-end sm:self-center shrink-0">
        <span className="text-[11px] font-mono text-emerald-400 bg-emerald-500/10 border border-emerald-500/30 px-2.5 py-1 rounded-md">
          Zero Live Money Movement
        </span>
      </div>
    </div>
  );
};
