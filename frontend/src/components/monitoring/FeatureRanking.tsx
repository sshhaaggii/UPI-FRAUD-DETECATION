import React from 'react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip } from 'recharts';
import { LogisticCoefficientsData } from '../../types';
import { HelpCircle, BarChart3, Binary } from 'lucide-react';

interface FeatureRankingProps {
  logisticCoefficients?: LogisticCoefficientsData | null;
}

export const FeatureRanking: React.FC<FeatureRankingProps> = ({ logisticCoefficients }) => {
  const [activeTab, setActiveTab] = React.useState<'importance' | 'odds_ratios'>('importance');

  const defaultFeatureData = [
    { feature: 'amount_to_avg_ratio', importance: 0.31, label: 'Amount vs. 30d Avg Ratio' },
    { feature: 'txn_velocity_10m', importance: 0.24, label: '10-Min Velocity Count' },
    { feature: 'receiver_risk_flag', importance: 0.18, label: 'Beneficiary Spam Flag' },
    { feature: 'device_changed', importance: 0.12, label: 'New Device Signature' },
    { feature: 'location_changed', importance: 0.08, label: 'Geographic City Jump' },
    { feature: 'account_age_days', importance: 0.05, label: 'Account Age (Freshness)' },
    { feature: 'hour_of_day', importance: 0.04, label: 'Unusual Hour of Day' },
    { feature: 'is_new_recipient', importance: 0.03, label: 'First-time Recipient' },
  ];

  const oddsRatioItems = React.useMemo(() => {
    if (!logisticCoefficients?.odds_ratios) return [];
    return Object.entries(logisticCoefficients.odds_ratios)
      .map(([feature, ratio]) => ({
        feature,
        coefficient: logisticCoefficients.coefficients[feature] ?? 0,
        oddsRatio: ratio
      }))
      .sort((a, b) => b.oddsRatio - a.oddsRatio);
  }, [logisticCoefficients]);

  return (
    <div className="bg-slate-800/60 border border-slate-700/60 rounded-xl p-5 shadow-sm">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h3 className="text-sm font-semibold text-white">Feature Explainability & Odds Ratios</h3>
          <p className="text-xs text-slate-400">Direct statistical drivers and linear log-odds attribution</p>
        </div>

        <div className="flex bg-slate-900/60 p-1 rounded-lg border border-slate-700 text-xs">
          <button
            onClick={() => setActiveTab('importance')}
            className={`px-3 py-1 rounded flex items-center space-x-1 transition-colors ${
              activeTab === 'importance'
                ? 'bg-indigo-600 text-white font-medium'
                : 'text-slate-400 hover:text-white'
            }`}
          >
            <BarChart3 className="w-3.5 h-3.5" />
            <span>Relative Weight</span>
          </button>
          <button
            onClick={() => setActiveTab('odds_ratios')}
            className={`px-3 py-1 rounded flex items-center space-x-1 transition-colors ${
              activeTab === 'odds_ratios'
                ? 'bg-indigo-600 text-white font-medium'
                : 'text-slate-400 hover:text-white'
            }`}
          >
            <Binary className="w-3.5 h-3.5" />
            <span>Odds Ratios (exp(β))</span>
          </button>
        </div>
      </div>

      {activeTab === 'importance' ? (
        <div className="h-64 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              layout="vertical"
              data={defaultFeatureData}
              margin={{ top: 10, right: 20, left: 110, bottom: 0 }}
            >
              <XAxis type="number" stroke="#64748b" fontSize={11} tickFormatter={(val) => `${(val * 100).toFixed(0)}%`} />
              <YAxis type="category" dataKey="label" stroke="#94a3b8" fontSize={11} tickLine={false} width={150} />
              <Tooltip
                contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '8px', fontSize: '12px' }}
                formatter={(val: number) => [`${(val * 100).toFixed(1)}%`, 'Relative Weight']}
              />
              <Bar dataKey="importance" fill="#6366f1" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      ) : (
        <div className="h-64 overflow-y-auto pr-1">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-900/50 text-slate-400 sticky top-0 uppercase">
              <tr>
                <th className="py-2 px-3">Feature</th>
                <th className="py-2 px-3 text-right">Log-Odds (β)</th>
                <th className="py-2 px-3 text-right">Odds Ratio (e^β)</th>
                <th className="py-2 px-3 text-center">Effect</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-700/40 text-slate-300">
              {oddsRatioItems.map((item, idx) => {
                const isRisk = item.coefficient > 0;
                return (
                  <tr key={idx} className="hover:bg-slate-700/30">
                    <td className="py-2 px-3 font-mono text-slate-200">{item.feature}</td>
                    <td className="py-2 px-3 text-right font-mono">
                      {item.coefficient > 0 ? `+${item.coefficient.toFixed(3)}` : item.coefficient.toFixed(3)}
                    </td>
                    <td className="py-2 px-3 text-right font-mono font-semibold text-white">
                      {item.oddsRatio.toFixed(2)}x
                    </td>
                    <td className="py-2 px-3 text-center">
                      <span
                        className={`inline-block px-1.5 py-0.5 rounded text-[10px] font-semibold ${
                          isRisk
                            ? 'bg-rose-500/20 text-rose-300'
                            : 'bg-emerald-500/20 text-emerald-300'
                        }`}
                      >
                        {isRisk ? 'Increases Risk' : 'Protective Factor'}
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
