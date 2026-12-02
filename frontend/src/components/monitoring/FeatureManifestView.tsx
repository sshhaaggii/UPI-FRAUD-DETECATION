import React from 'react';
import { FeatureManifestData } from '../../types';
import { ShieldCheck, FileCheck, Layers, AlertCircle } from 'lucide-react';

interface FeatureManifestViewProps {
  manifest: FeatureManifestData;
}

export const FeatureManifestView: React.FC<FeatureManifestViewProps> = ({ manifest }) => {
  return (
    <div className="bg-slate-800/60 border border-slate-700/60 rounded-xl p-5 shadow-sm mb-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between pb-4 border-b border-slate-700/60 gap-3">
        <div>
          <div className="flex items-center space-x-2">
            <ShieldCheck className="w-5 h-5 text-emerald-400" />
            <h3 className="text-base font-semibold text-white">Pre-Authorization Feature Manifest</h3>
            <span className="px-2 py-0.5 text-xs font-mono font-medium rounded-full bg-emerald-500/10 text-emerald-300 border border-emerald-500/20">
              Version: {manifest.version}
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Formal definition of strictly pre-authorization behavioral and velocity signals evaluated at payment initiation time.
          </p>
        </div>

        <div className="flex items-center space-x-2 text-xs bg-slate-900/60 px-3 py-1.5 rounded-lg border border-slate-700">
          <Layers className="w-4 h-4 text-indigo-400" />
          <span className="text-slate-300">
            <strong>{manifest.numerical_features_count}</strong> Numerical + <strong>{manifest.categorical_features_count}</strong> Categorical
          </span>
        </div>
      </div>

      <div className="mt-3 p-3 bg-emerald-500/10 border border-emerald-500/20 rounded-lg text-emerald-300 text-xs flex items-center space-x-2">
        <FileCheck className="w-4 h-4 flex-shrink-0" />
        <span>
          <strong>Data Isolation Guarantee:</strong> {manifest.isolation_guarantee}
        </span>
      </div>

      <div className="overflow-x-auto mt-4">
        <table className="w-full text-left text-sm text-slate-300">
          <thead className="bg-slate-900/40 text-xs text-slate-400 font-medium uppercase tracking-wider">
            <tr>
              <th className="py-2.5 px-3">Feature Name</th>
              <th className="py-2.5 px-3">Data Type</th>
              <th className="py-2.5 px-3">Transform</th>
              <th className="py-2.5 px-3 text-center">Available at Txn Time</th>
              <th className="py-2.5 px-3">Risk Signal & Behavioral Intuition</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-700/40 text-xs">
            {manifest.features.map((f, idx) => (
              <tr key={idx} className="hover:bg-slate-700/30 transition-colors">
                <td className="py-2.5 px-3 font-mono font-semibold text-indigo-300">
                  {f.name}
                </td>
                <td className="py-2.5 px-3 font-mono text-slate-400 uppercase">
                  {f.type}
                </td>
                <td className="py-2.5 px-3 font-mono text-slate-400">
                  {f.transform}
                </td>
                <td className="py-2.5 px-3 text-center">
                  <span className="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-semibold bg-emerald-500/20 text-emerald-300">
                    Yes (Pre-Auth)
                  </span>
                </td>
                <td className="py-2.5 px-3 text-slate-300">
                  <strong>{f.fraud_signal}</strong> — <span className="text-slate-400">{f.rationale}</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
