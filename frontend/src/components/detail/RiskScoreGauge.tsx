import React from 'react';
import { RiskScoreData } from '../../types';
import { RiskBadge } from '../common/RiskBadge';
import { ShieldCheck, ShieldAlert, Cpu, Scale, AlertCircle } from 'lucide-react';

interface RiskScoreGaugeProps {
  scoreData?: RiskScoreData;
}

export const RiskScoreGauge: React.FC<RiskScoreGaugeProps> = ({ scoreData }) => {
  if (!scoreData) {
    return (
      <div className="bg-slate-800/60 border border-slate-700/60 rounded-xl p-5 shadow-sm text-center text-slate-400 text-sm">
        No risk assessment available for this transaction.
      </div>
    );
  }

  const score = scoreData.risk_score;
  const getScoreColor = (s: number) => {
    if (s < 30) return 'text-emerald-400 stroke-emerald-500';
    if (s < 70) return 'text-amber-400 stroke-amber-500';
    return 'text-rose-400 stroke-rose-500';
  };

  const getRecommendationBadge = (rec: string) => {
    switch (rec) {
      case 'ALLOW':
        return (
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-md text-xs font-bold bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
            <ShieldCheck className="w-4 h-4" /> ALLOW TRANSFER
          </span>
        );
      case 'CHALLENGE_OTP':
        return (
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-md text-xs font-bold bg-amber-500/20 text-amber-400 border border-amber-500/30">
            <AlertCircle className="w-4 h-4" /> STEP-UP AUTH (OTP)
          </span>
        );
      case 'BLOCK':
        return (
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-md text-xs font-bold bg-rose-500/20 text-rose-400 border border-rose-500/30">
            <ShieldAlert className="w-4 h-4" /> BLOCK TRANSACTION
          </span>
        );
      default:
        return null;
    }
  };

  // Circumference for radial progress circle
  const radius = 52;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (score / 100) * circumference;

  return (
    <div className="bg-slate-800/60 border border-slate-700/60 rounded-xl p-5 shadow-sm mb-6">
      <div className="flex flex-col md:flex-row items-center justify-between gap-6">
        {/* Radial Meter */}
        <div className="flex items-center gap-6">
          <div className="relative w-32 h-32 flex items-center justify-center shrink-0">
            <svg className="w-full h-full transform -rotate-90" viewBox="0 0 120 120">
              <circle
                cx="60"
                cy="60"
                r={radius}
                className="stroke-slate-800"
                strokeWidth="10"
                fill="transparent"
              />
              <circle
                cx="60"
                cy="60"
                r={radius}
                className={getScoreColor(score)}
                strokeWidth="10"
                strokeDasharray={circumference}
                strokeDashoffset={strokeDashoffset}
                strokeLinecap="round"
                fill="transparent"
                style={{ transition: 'stroke-dashoffset 0.8s ease-in-out' }}
              />
            </svg>
            <div className="absolute flex flex-col items-center justify-center text-center">
              <span className="text-3xl font-black text-white">{score.toFixed(0)}</span>
              <span className="text-[10px] text-slate-400 font-semibold uppercase tracking-wider">Score / 100</span>
            </div>
          </div>

          <div>
            <div className="flex items-center gap-2 mb-1.5">
              <h3 className="text-base font-bold text-white">Hybrid Risk Assessment</h3>
              <RiskBadge tier={scoreData.risk_tier} score={score} />
            </div>
            <p className="text-xs text-slate-400 max-w-sm mb-3">
              Calculated using weighted ensemble blending probabilistic machine learning inferences with deterministic heuristic guardrails.
            </p>
            <div>{getRecommendationBadge(scoreData.recommendation)}</div>
          </div>
        </div>

        {/* Engine Breakdown Pills */}
        <div className="w-full md:w-auto flex flex-col sm:flex-row md:flex-col gap-3 bg-slate-900/70 p-4 rounded-xl border border-slate-700/60 text-xs">
          <div className="flex items-center justify-between gap-6">
            <div className="flex items-center gap-2 text-slate-300">
              <Cpu className="w-4 h-4 text-indigo-400" />
              <span>ML Model Fraud Probability:</span>
            </div>
            <span className="font-mono font-bold text-indigo-400">
              {(scoreData.ml_probability * 100).toFixed(1)}%
            </span>
          </div>

          <div className="flex items-center justify-between gap-6">
            <div className="flex items-center gap-2 text-slate-300">
              <Scale className="w-4 h-4 text-amber-400" />
              <span>Rule Heuristic Penalty Points:</span>
            </div>
            <span className="font-mono font-bold text-amber-400">
              +{scoreData.rule_score || scoreData.triggered_rules.reduce((acc, r) => acc + r.impact, 0)} pts
            </span>
          </div>
        </div>
      </div>

      {/* Non-accusatory Disclaimer Note */}
      <div className="mt-4 pt-3 border-t border-slate-700/50 flex items-center gap-2 text-[11px] text-slate-400">
        <AlertCircle className="w-3.5 h-3.5 text-slate-500 shrink-0" />
        <span>
          <strong>Ethical Scoring Standard:</strong> Risk scores indicate pattern anomalies and statistical deviations. They do not constitute conclusive proof of fraud. Human triage or OTP verification is standard procedure for elevated scores.
        </span>
      </div>
    </div>
  );
};
