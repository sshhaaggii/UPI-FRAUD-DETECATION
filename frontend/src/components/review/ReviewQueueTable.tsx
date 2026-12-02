import React from 'react';
import { TransactionItem } from '../../types';
import { RiskBadge } from '../common/RiskBadge';
import { StatusBadge } from '../common/StatusBadge';
import { EmptyState } from '../common/EmptyState';
import {
  AlertCircle,
  ArrowRight,
  CheckCircle,
  Clock,
  ShieldAlert,
  XCircle,
  HelpCircle,
  UserCheck,
  UserPlus
} from 'lucide-react';

interface ReviewQueueTableProps {
  items: TransactionItem[];
  onSelectTransaction: (id: string) => void;
  onQuickDecision?: (id: string, decision: string) => void;
  onClaim?: (id: string) => void;
}

export const ReviewQueueTable: React.FC<ReviewQueueTableProps> = ({
  items,
  onSelectTransaction,
  onQuickDecision,
  onClaim
}) => {
  const [filterPriority, setFilterPriority] = React.useState<string>('ALL');

  const filteredItems = items.filter(t => {
    if (filterPriority === 'ALL') return true;
    return t.review?.priority === filterPriority || t.risk_score?.risk_tier === filterPriority;
  });

  if (filteredItems.length === 0) {
    return (
      <EmptyState
        title="Review Queue Clear"
        description="There are currently no transactions pending manual analyst investigation. All flagged items have been triaged."
      />
    );
  }

  return (
    <div className="bg-slate-800/60 border border-slate-700/60 rounded-xl overflow-hidden shadow-sm">
      <div className="p-4 bg-slate-900/60 border-b border-slate-700/60 flex flex-wrap items-center justify-between gap-3 text-xs">
        <div className="flex items-center gap-2">
          <span className="font-semibold text-white">Pending Cases: {filteredItems.length}</span>
          <span className="text-slate-400">• High & Critical severity requiring manual triage</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-slate-400">Filter Severity:</span>
          <select
            value={filterPriority}
            onChange={(e) => setFilterPriority(e.target.value)}
            className="bg-slate-900 border border-slate-700 rounded-md px-2 py-1 text-slate-300 focus:outline-none focus:border-indigo-500"
          >
            <option value="ALL">All Priorities</option>
            <option value="CRITICAL">Critical</option>
            <option value="HIGH">High</option>
            <option value="MEDIUM">Medium</option>
          </select>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="bg-slate-900/40 border-b border-slate-700/60 text-slate-400 uppercase tracking-wider text-[11px]">
              <th className="py-3 px-3.5">Priority & Case Ref</th>
              <th className="py-3 px-3.5">Assigned Analyst</th>
              <th className="py-3 px-3.5">Payer Token</th>
              <th className="py-3 px-3.5">Payee Token</th>
              <th className="py-3 px-3.5">Amount</th>
              <th className="py-3 px-3.5">Risk Score</th>
              <th className="py-3 px-3.5">Key Trigger</th>
              <th className="py-3 px-3.5 text-right">Quick Triage</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800">
            {filteredItems.map((txn) => {
              const keyTrigger = txn.risk_score?.triggered_rules?.[0]?.rule_name || txn.scenario_type;
              const analystName = txn.review?.analyst_name;

              return (
                <tr
                  key={txn.id}
                  className="hover:bg-slate-800/50 transition-colors cursor-pointer group"
                  onClick={() => onSelectTransaction(txn.id)}
                >
                  <td className="py-3.5 px-3.5">
                    <div className="flex items-center gap-2">
                      <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                        (txn.review?.priority || txn.risk_score?.risk_tier) === 'CRITICAL'
                          ? 'bg-rose-500/20 text-rose-300 border border-rose-500/40'
                          : 'bg-amber-500/20 text-amber-300 border border-amber-500/40'
                      }`}>
                        {txn.review?.priority || txn.risk_score?.risk_tier}
                      </span>
                      <span className="font-mono font-medium text-white">{txn.txn_reference}</span>
                    </div>
                    <div className="text-[11px] text-slate-500 mt-0.5">
                      Flagged {new Date(txn.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                    </div>
                  </td>
                  <td className="py-3.5 px-3.5" onClick={(e) => e.stopPropagation()}>
                    {analystName ? (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] bg-indigo-500/10 text-indigo-300 border border-indigo-500/20">
                        <UserCheck className="w-3 h-3 text-indigo-400" />
                        <span>{analystName}</span>
                      </span>
                    ) : (
                      <button
                        onClick={() => onClaim?.(txn.id)}
                        className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] bg-slate-800 hover:bg-indigo-600 text-slate-400 hover:text-white border border-slate-700 transition-colors"
                        title="Claim this transaction for investigation"
                      >
                        <UserPlus className="w-3 h-3" />
                        <span>Claim</span>
                      </button>
                    )}
                  </td>
                  <td className="py-3.5 px-3.5 font-mono text-slate-300">
                    <div>{txn.masked_payer_vpa || txn.sender_vpa}</div>
                  </td>
                  <td className="py-3.5 px-3.5 font-mono text-slate-300">
                    <div>{txn.masked_payee_vpa || txn.receiver_vpa}</div>
                  </td>
                  <td className="py-3.5 px-3.5 font-bold text-white">
                    ₹{txn.amount.toLocaleString('en-IN', { minimumFractionDigits: 2 })}
                  </td>
                  <td className="py-3.5 px-3.5">
                    <RiskBadge
                      score={txn.risk_score?.risk_score}
                      tier={txn.risk_score?.risk_tier || 'HIGH'}
                      showScore={true}
                    />
                  </td>
                  <td className="py-3.5 px-3.5 text-slate-400 truncate max-w-xs" title={keyTrigger}>
                    {keyTrigger}
                  </td>
                  <td className="py-3.5 px-3.5 text-right" onClick={(e) => e.stopPropagation()}>
                    <div className="flex items-center justify-end gap-1.5">
                      <button
                        onClick={() => onQuickDecision?.(txn.id, 'LEGITIMATE')}
                        title="Mark as Legitimate (Genuine)"
                        className="p-1.5 rounded bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 transition-colors"
                      >
                        <CheckCircle className="w-3.5 h-3.5" />
                      </button>
                      <button
                        onClick={() => onQuickDecision?.(txn.id, 'INCONCLUSIVE')}
                        title="Mark as Inconclusive (Monitor)"
                        className="p-1.5 rounded bg-amber-500/10 hover:bg-amber-500/20 text-amber-400 border border-amber-500/30 transition-colors"
                      >
                        <HelpCircle className="w-3.5 h-3.5" />
                      </button>
                      <button
                        onClick={() => onQuickDecision?.(txn.id, 'CONFIRMED_FRAUD')}
                        title="Confirm Fraud & Block"
                        className="p-1.5 rounded bg-rose-500/10 hover:bg-rose-500/20 text-rose-400 border border-rose-500/30 transition-colors"
                      >
                        <XCircle className="w-3.5 h-3.5" />
                      </button>
                      <button
                        onClick={() => onSelectTransaction(txn.id)}
                        className="p-1.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 transition-colors ml-1"
                        title="Open full case investigation"
                      >
                        <ArrowRight className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
};
