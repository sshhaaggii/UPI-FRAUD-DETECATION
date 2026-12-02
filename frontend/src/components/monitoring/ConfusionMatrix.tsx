import React from 'react';

interface ConfusionMatrixProps {
  matrix?: number[][];
}

export const ConfusionMatrix: React.FC<ConfusionMatrixProps> = ({ matrix }) => {
  // Default benchmark numbers if matrix not supplied
  const m = matrix || [
    [5730, 0],
    [3, 267]
  ];

  const tn = m[0][0];
  const fp = m[0][1];
  const fn = m[1][0];
  const tp = m[1][1];

  return (
    <div className="bg-slate-800/60 border border-slate-700/60 rounded-xl p-5 shadow-sm mb-6">
      <div className="mb-4">
        <h3 className="text-sm font-semibold text-white">Validation Confusion Matrix (Stratified Test Split)</h3>
        <p className="text-xs text-slate-400">Classification outcomes on 6,000 held-out evaluation transactions</p>
      </div>

      <div className="max-w-md mx-auto grid grid-cols-2 gap-3 text-xs font-mono">
        {/* True Negative */}
        <div className="p-4 bg-emerald-500/10 border border-emerald-500/30 rounded-xl text-center">
          <div className="text-[11px] text-emerald-400 font-bold uppercase tracking-wider mb-1">True Negatives (TN)</div>
          <div className="text-2xl font-black text-white">{tn.toLocaleString()}</div>
          <div className="text-[10px] text-slate-400 mt-1">Normal transfers correctly permitted</div>
        </div>

        {/* False Positive */}
        <div className="p-4 bg-amber-500/10 border border-amber-500/30 rounded-xl text-center">
          <div className="text-[11px] text-amber-400 font-bold uppercase tracking-wider mb-1">False Positives (FP)</div>
          <div className="text-2xl font-black text-white">{fp.toLocaleString()}</div>
          <div className="text-[10px] text-slate-400 mt-1">Normal transfers flagged in error</div>
        </div>

        {/* False Negative */}
        <div className="p-4 bg-rose-500/10 border border-rose-500/30 rounded-xl text-center">
          <div className="text-[11px] text-rose-400 font-bold uppercase tracking-wider mb-1">False Negatives (FN)</div>
          <div className="text-2xl font-black text-white">{fn.toLocaleString()}</div>
          <div className="text-[10px] text-slate-400 mt-1">Fraud transfers missed</div>
        </div>

        {/* True Positive */}
        <div className="p-4 bg-indigo-500/10 border border-indigo-500/30 rounded-xl text-center">
          <div className="text-[11px] text-indigo-400 font-bold uppercase tracking-wider mb-1">True Positives (TP)</div>
          <div className="text-2xl font-black text-white">{tp.toLocaleString()}</div>
          <div className="text-[10px] text-slate-400 mt-1">Fraud accurately intercepted</div>
        </div>
      </div>
    </div>
  );
};
