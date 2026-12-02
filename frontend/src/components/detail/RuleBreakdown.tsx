import React from 'react';
import { RuleTrigger, RiskFactor } from '../../types';
import { ShieldAlert, Zap, AlertTriangle, CheckCircle } from 'lucide-react';

interface RuleBreakdownProps {
  triggeredRules: RuleTrigger[];
  topFactors: RiskFactor[];
}

export const RuleBreakdown: React.FC<RuleBreakdownProps> = ({ triggeredRules, topFactors }) => {
  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
      {/* Triggered Heuristics Card */}
      <div className="bg-slate-800/60 border border-slate-700/60 rounded-xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <Zap className="w-4 h-4 text-amber-400" />
            <h3 className="text-sm font-semibold text-white">Triggered Heuristic Rules</h3>
          </div>
          <span className="text-xs font-semibold px-2 py-0.5 rounded bg-slate-800 text-slate-300 border border-slate-700">
            {triggeredRules.length} Matched
          </span>
        </div>

        {triggeredRules.length === 0 ? (
          <div className="p-6 text-center text-xs text-slate-400 bg-slate-900/40 rounded-lg border border-slate-800">
            <CheckCircle className="w-5 h-5 text-emerald-400 mx-auto mb-1.5" />
            <span>No heuristic risk rules were triggered. Parameters within normal bounds.</span>
          </div>
        ) : (
          <div className="space-y-3">
            {triggeredRules.map((rule, idx) => (
              <div
                key={idx}
                className="p-3 bg-slate-900/60 border border-slate-800 rounded-lg flex items-start justify-between gap-3 text-xs"
              >
                <div>
                  <div className="font-semibold text-white flex items-center gap-1.5">
                    <span className="text-amber-400 font-mono text-[11px]">{rule.rule_code}</span>
                    <span>• {rule.rule_name}</span>
                  </div>
                  <p className="text-slate-400 mt-1 leading-relaxed">{rule.description}</p>
                </div>
                <div className="shrink-0 font-mono font-bold text-amber-400 bg-amber-500/10 border border-amber-500/20 px-2 py-0.5 rounded text-[11px]">
                  +{rule.impact} pts
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Top Behavioral Factors */}
      <div className="bg-slate-800/60 border border-slate-700/60 rounded-xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <ShieldAlert className="w-4 h-4 text-indigo-400" />
            <h3 className="text-sm font-semibold text-white">Top Contributing Risk Factors</h3>
          </div>
          <span className="text-xs text-slate-400">Explainable AI signals</span>
        </div>

        {topFactors.length === 0 ? (
          <div className="p-6 text-center text-xs text-slate-400 bg-slate-900/40 rounded-lg border border-slate-800">
            <CheckCircle className="w-5 h-5 text-emerald-400 mx-auto mb-1.5" />
            <span>Behavior consistent with standard user profile history.</span>
          </div>
        ) : (
          <div className="space-y-3">
            {topFactors.map((factor, idx) => {
              const impactColor =
                factor.impact === 'CRITICAL'
                  ? 'text-rose-400 border-rose-500/30 bg-rose-500/10'
                  : factor.impact === 'HIGH'
                  ? 'text-rose-400 border-rose-500/20 bg-rose-500/10'
                  : factor.impact === 'MEDIUM'
                  ? 'text-amber-400 border-amber-500/20 bg-amber-500/10'
                  : 'text-emerald-400 border-emerald-500/20 bg-emerald-500/10';

              return (
                <div
                  key={idx}
                  className="p-3 bg-slate-900/60 border border-slate-800 rounded-lg flex items-start justify-between gap-3 text-xs"
                >
                  <div>
                    <div className="font-semibold text-white">{factor.feature}</div>
                    <p className="text-slate-400 mt-1 leading-relaxed">{factor.description}</p>
                  </div>
                  <span className={`shrink-0 font-semibold px-2 py-0.5 rounded text-[10px] uppercase border ${impactColor}`}>
                    {factor.impact}
                  </span>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
};
