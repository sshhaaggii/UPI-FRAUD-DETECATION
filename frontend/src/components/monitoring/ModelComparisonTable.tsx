import React from 'react';
import { ModelComparisonData, ModelComparisonItem } from '../../types';
import { Award, Zap, CheckCircle2, ShieldAlert, Cpu } from 'lucide-react';

interface ModelComparisonTableProps {
  comparison: ModelComparisonData;
}

export const ModelComparisonTable: React.FC<ModelComparisonTableProps> = ({ comparison }) => {
  return (
    <div className="bg-slate-800/60 border border-slate-700/60 rounded-xl p-5 shadow-sm mb-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between pb-4 border-b border-slate-700/60 gap-3">
        <div>
          <div className="flex items-center space-x-2">
            <Cpu className="w-5 h-5 text-indigo-400" />
            <h3 className="text-base font-semibold text-white">Comparative Model Benchmark Evaluation</h3>
            <span className="px-2 py-0.5 text-xs font-medium rounded-full bg-indigo-500/10 text-indigo-300 border border-indigo-500/20">
              Stratified 80/20 Split (N={comparison.dataset_size.toLocaleString()})
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Standardized evaluation on {comparison.test_size.toLocaleString()} held-out transactions with 4.5% synthetic fraud incidence.
          </p>
        </div>

        <div className="flex items-center space-x-2 text-xs text-slate-400">
          <span className="inline-block w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
          <span>Active In Production: <strong className="text-white font-mono">{comparison.active_production_model}</strong></span>
        </div>
      </div>

      <div className="overflow-x-auto mt-4">
        <table className="w-full text-left text-sm text-slate-300">
          <thead className="bg-slate-900/40 text-xs text-slate-400 font-medium uppercase tracking-wider">
            <tr>
              <th className="py-3 px-4">Model Architecture</th>
              <th className="py-3 px-4 text-center">Inference Latency</th>
              <th className="py-3 px-4 text-center">ROC-AUC</th>
              <th className="py-3 px-4 text-center">PR-AUC</th>
              <th className="py-3 px-4 text-center">Recall</th>
              <th className="py-3 px-4 text-center">Precision</th>
              <th className="py-3 px-4 text-center">F1-Score</th>
              <th className="py-3 px-4 text-center">Brier Calibration</th>
              <th className="py-3 px-4 text-center">Role / Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-700/40">
            {comparison.models.map((m: ModelComparisonItem, idx: number) => {
              const isTree = m.model_name.includes('HistGradient') || m.model_name.includes('hgbc');
              const isLogistic = m.model_name.includes('Logistic');
              const isRules = m.model_name.includes('Rules');

              return (
                <tr
                  key={idx}
                  className={`hover:bg-slate-700/30 transition-colors ${
                    isTree ? 'bg-indigo-950/20' : ''
                  }`}
                >
                  <td className="py-3.5 px-4 font-medium text-white">
                    <div className="flex items-center space-x-2">
                      {isTree && <Award className="w-4 h-4 text-indigo-400" />}
                      {isLogistic && <Zap className="w-4 h-4 text-amber-400" />}
                      {isRules && <ShieldAlert className="w-4 h-4 text-sky-400" />}
                      <span>{m.model_name}</span>
                    </div>
                  </td>
                  <td className="py-3.5 px-4 text-center font-mono text-xs">
                    {m.latency_ms_per_txn !== undefined ? `${m.latency_ms_per_txn.toFixed(2)} ms` : '< 0.05 ms'}
                  </td>
                  <td className="py-3.5 px-4 text-center font-semibold text-emerald-400">
                    {(m.roc_auc * 100).toFixed(2)}%
                  </td>
                  <td className="py-3.5 px-4 text-center font-semibold text-emerald-400">
                    {(m.pr_auc * 100).toFixed(2)}%
                  </td>
                  <td className="py-3.5 px-4 text-center">
                    {(m.recall * 100).toFixed(1)}%
                  </td>
                  <td className="py-3.5 px-4 text-center">
                    {(m.precision * 100).toFixed(1)}%
                  </td>
                  <td className="py-3.5 px-4 text-center font-semibold text-white">
                    {(m.f1_score * 100).toFixed(2)}%
                  </td>
                  <td className="py-3.5 px-4 text-center font-mono text-xs text-slate-400">
                    {m.brier_score !== undefined ? m.brier_score.toFixed(4) : 'N/A'}
                  </td>
                  <td className="py-3.5 px-4 text-center">
                    {isTree ? (
                      <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold bg-indigo-500/20 text-indigo-300 border border-indigo-500/30">
                        Production Candidate
                      </span>
                    ) : isLogistic ? (
                      <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-amber-500/20 text-amber-300 border border-amber-500/30">
                        Interpretable Baseline
                      </span>
                    ) : (
                      <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-sky-500/20 text-sky-300 border border-sky-500/30">
                        Heuristic Baseline
                      </span>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <div className="mt-3 grid grid-cols-1 md:grid-cols-3 gap-3 pt-3 border-t border-slate-700/40 text-xs text-slate-400">
        <div>
          <strong className="text-slate-200">Rules Baseline:</strong> Deterministic sanity-check rules for offline sanity tests.
        </div>
        <div>
          <strong className="text-slate-200">Logistic Regression:</strong> Linear log-odds interpretability and exact odds-ratio decomposition.
        </div>
        <div>
          <strong className="text-slate-200">HistGradientBoosting:</strong> Captures high-dimensional feature interaction thresholds.
        </div>
      </div>
    </div>
  );
};
