import React from 'react';
import { TransactionItem } from '../../types';
import { RiskBadge } from '../common/RiskBadge';
import { StatusBadge } from '../common/StatusBadge';
import { ArrowRight, QrCode, Smartphone, Send, ArrowUpRight } from 'lucide-react';

interface RecentActivityProps {
  transactions: TransactionItem[];
  onSelectTransaction: (id: string) => void;
  onViewAll: () => void;
}

export const RecentActivity: React.FC<RecentActivityProps> = ({
  transactions,
  onSelectTransaction,
  onViewAll,
}) => {
  const getChannelIcon = (ch: string) => {
    switch (ch) {
      case 'QR_CODE': return <QrCode className="w-3.5 h-3.5" />;
      case 'P2M': return <Smartphone className="w-3.5 h-3.5" />;
      default: return <Send className="w-3.5 h-3.5" />;
    }
  };

  return (
    <div className="bg-slate-800/60 border border-slate-700/60 rounded-xl p-5 shadow-sm mt-6">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h3 className="text-sm font-semibold text-white">Live Synthetic Transaction Activity</h3>
          <p className="text-xs text-slate-400">Stream of recently processed transfers with live scoring</p>
        </div>
        <button
          onClick={onViewAll}
          className="flex items-center gap-1 text-xs font-semibold text-indigo-400 hover:text-indigo-300 transition-colors"
        >
          <span>View All Transactions</span>
          <ArrowRight className="w-3.5 h-3.5" />
        </button>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="border-b border-slate-700/60 text-slate-400 uppercase tracking-wider text-[11px]">
              <th className="py-2.5 px-3">Reference & Time</th>
              <th className="py-2.5 px-3">Payer $\rightarrow$ Payee</th>
              <th className="py-2.5 px-3">Amount</th>
              <th className="py-2.5 px-3">Channel</th>
              <th className="py-2.5 px-3">Risk Tier</th>
              <th className="py-2.5 px-3">Status</th>
              <th className="py-2.5 px-3 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/80">
            {transactions.slice(0, 6).map((txn) => (
              <tr
                key={txn.id}
                className="hover:bg-slate-800/40 transition-colors cursor-pointer group"
                onClick={() => onSelectTransaction(txn.id)}
              >
                <td className="py-3 px-3">
                  <div className="font-mono font-medium text-white">{txn.txn_reference}</div>
                  <div className="text-[11px] text-slate-400">{new Date(txn.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })} • {txn.location_city || txn.city}</div>
                </td>
                <td className="py-3 px-3">
                  <div className="text-slate-300 font-mono text-[11px]">{txn.masked_payer_vpa || txn.sender_vpa}</div>
                  <div className="text-slate-500 font-mono text-[11px]">$\rightarrow$ {txn.masked_payee_vpa || txn.receiver_vpa}</div>
                </td>
                <td className="py-3 px-3 font-semibold text-white">
                  ₹{txn.amount.toLocaleString('en-IN', { minimumFractionDigits: 2 })}
                </td>
                <td className="py-3 px-3">
                  <span className="inline-flex items-center gap-1 text-[11px] text-slate-400 bg-slate-800 border border-slate-700 px-2 py-0.5 rounded">
                    {getChannelIcon(txn.channel)}
                    <span>{txn.channel}</span>
                  </span>
                </td>
                <td className="py-3 px-3">
                  <RiskBadge
                    score={txn.risk_score?.risk_score}
                    tier={txn.risk_score?.risk_tier || 'LOW'}
                    showScore={true}
                  />
                </td>
                <td className="py-3 px-3">
                  <StatusBadge status={txn.status} />
                </td>
                <td className="py-3 px-3 text-right">
                  <button className="text-indigo-400 hover:text-white p-1 rounded hover:bg-slate-700 transition-colors">
                    <ArrowUpRight className="w-4 h-4" />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
