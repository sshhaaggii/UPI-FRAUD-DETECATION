import React from 'react';
import { TransactionItem } from '../../types';
import { StatusBadge } from '../common/StatusBadge';
import { Shield, Smartphone, QrCode, Send, MapPin, Calendar, Hash, UserCheck, ShieldCheck } from 'lucide-react';

interface TransactionSummaryProps {
  transaction: TransactionItem;
}

export const TransactionSummary: React.FC<TransactionSummaryProps> = ({ transaction }) => {
  return (
    <div className="bg-slate-800/60 border border-slate-700/60 rounded-xl p-5 shadow-sm mb-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-4 mb-4 border-b border-slate-700/60 gap-3">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-lg font-bold text-white font-mono">{transaction.txn_reference}</h2>
            <StatusBadge status={transaction.status} />
          </div>
          <p className="text-xs text-slate-400 mt-1 flex items-center gap-1.5">
            <Calendar className="w-3.5 h-3.5" />
            <span>Initiated on {new Date(transaction.timestamp).toLocaleString([], { dateStyle: 'long', timeStyle: 'medium' })}</span>
          </p>
        </div>
        <div className="text-left sm:text-right">
          <div className="text-2xl font-black text-white tracking-tight">
            ₹{transaction.amount.toLocaleString('en-IN', { minimumFractionDigits: 2 })}
          </div>
          <span className="text-xs text-slate-400 font-mono">Currency: {transaction.currency}</span>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 text-xs">
        {/* Payer Card */}
        <div className="bg-slate-900/60 p-3.5 rounded-lg border border-slate-800">
          <div className="text-slate-400 font-medium mb-1">Payer (Pseudonymized)</div>
          <div className="text-white font-mono font-semibold text-sm">{transaction.masked_payer_vpa || transaction.sender_vpa}</div>
          <div className="text-[11px] text-slate-500 font-mono mt-1 truncate" title={transaction.payer_token}>
            Token: {transaction.payer_token}
          </div>
        </div>

        {/* Payee Card */}
        <div className="bg-slate-900/60 p-3.5 rounded-lg border border-slate-800">
          <div className="text-slate-400 font-medium mb-1">Beneficiary Payee</div>
          <div className="text-white font-mono font-semibold text-sm">{transaction.masked_payee_vpa || transaction.receiver_vpa}</div>
          <div className="text-[11px] text-slate-500 font-mono mt-1 truncate" title={transaction.payee_token}>
            Token: {transaction.payee_token}
          </div>
        </div>

        {/* Channel & Device */}
        <div className="bg-slate-900/60 p-3.5 rounded-lg border border-slate-800">
          <div className="text-slate-400 font-medium mb-1">Channel & Device Token</div>
          <div className="text-white font-semibold text-sm flex items-center gap-1.5">
            <span>{transaction.channel}</span>
            <span className="text-[11px] text-slate-400 font-normal">({transaction.scenario_type})</span>
          </div>
          <div className="text-[11px] text-slate-500 font-mono mt-1 truncate" title={transaction.device_fingerprint_token}>
            Dev: {transaction.device_fingerprint_token || 'DEV_TOK_DEFAULT'}
          </div>
        </div>

        {/* Geolocation & IP Hash */}
        <div className="bg-slate-900/60 p-3.5 rounded-lg border border-slate-800">
          <div className="text-slate-400 font-medium mb-1">Origin City & IP Hash</div>
          <div className="text-white font-semibold text-sm flex items-center gap-1">
            <MapPin className="w-3.5 h-3.5 text-indigo-400" />
            <span>{transaction.location_city || transaction.city}</span>
          </div>
          <div className="text-[11px] text-slate-500 font-mono mt-1 truncate" title={transaction.ip_hash}>
            IP Hash: {transaction.ip_hash || 'ip_hash_local'}
          </div>
        </div>
      </div>
    </div>
  );
};
