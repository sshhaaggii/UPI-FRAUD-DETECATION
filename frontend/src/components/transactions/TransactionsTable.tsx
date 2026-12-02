import React from 'react';
import { TransactionItem } from '../../types';
import { RiskBadge } from '../common/RiskBadge';
import { StatusBadge } from '../common/StatusBadge';
import { EmptyState } from '../common/EmptyState';
import { QrCode, Smartphone, Send, ArrowRight, ChevronLeft, ChevronRight } from 'lucide-react';

interface TransactionsTableProps {
  transactions: TransactionItem[];
  onSelectTransaction: (id: string) => void;
  onResetFilters?: () => void;
  currentPage?: number;
  totalPages?: number;
  totalCount?: number;
  onPageChange?: (page: number) => void;
}

export const TransactionsTable: React.FC<TransactionsTableProps> = ({
  transactions,
  onSelectTransaction,
  onResetFilters,
  currentPage: serverPage,
  totalPages: serverTotalPages,
  totalCount: serverTotalCount,
  onPageChange,
}) => {
  const [clientPage, setClientPage] = React.useState(1);
  const itemsPerPage = 10;

  const isServerPagination = onPageChange !== undefined;
  const activePage = isServerPagination ? (serverPage || 1) : clientPage;
  const activeTotalPages = isServerPagination ? (serverTotalPages || 1) : Math.ceil(transactions.length / itemsPerPage);
  const activeTotalCount = isServerPagination ? (serverTotalCount ?? transactions.length) : transactions.length;

  const displayedTxns = isServerPagination
    ? transactions
    : transactions.slice((clientPage - 1) * itemsPerPage, clientPage * itemsPerPage);

  const handlePageClick = (newPage: number) => {
    if (isServerPagination && onPageChange) {
      onPageChange(newPage);
    } else {
      setClientPage(newPage);
    }
  };

  const getChannelIcon = (ch: string) => {
    switch (ch) {
      case 'QR_CODE': return <QrCode className="w-3.5 h-3.5" />;
      case 'P2M': return <Smartphone className="w-3.5 h-3.5" />;
      default: return <Send className="w-3.5 h-3.5" />;
    }
  };

  if (transactions.length === 0) {
    return (
      <EmptyState
        title="No matching transactions"
        description="No transactions match the selected filters. Try broadening your criteria or reset filters."
        actionLabel={onResetFilters ? 'Reset All Filters' : undefined}
        onAction={onResetFilters}
      />
    );
  }

  const startRecord = isServerPagination
    ? (activePage - 1) * (transactions.length || 10) + 1
    : (activePage - 1) * itemsPerPage + 1;
  const endRecord = isServerPagination
    ? Math.min(startRecord + transactions.length - 1, activeTotalCount)
    : Math.min(activePage * itemsPerPage, transactions.length);

  return (
    <div className="bg-slate-800/60 border border-slate-700/60 rounded-xl overflow-hidden shadow-sm">
      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="bg-slate-900/60 border-b border-slate-700/60 text-slate-400 uppercase tracking-wider text-[11px]">
              <th className="py-3 px-3.5">Reference & Date</th>
              <th className="py-3 px-3.5">Payer Token (Masked)</th>
              <th className="py-3 px-3.5">Payee Token (Masked)</th>
              <th className="py-3 px-3.5">Amount (INR)</th>
              <th className="py-3 px-3.5">Channel</th>
              <th className="py-3 px-3.5">City</th>
              <th className="py-3 px-3.5">Risk Score</th>
              <th className="py-3 px-3.5">Status</th>
              <th className="py-3 px-3.5 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800">
            {displayedTxns.map((txn) => (
              <tr
                key={txn.id}
                onClick={() => onSelectTransaction(txn.id)}
                className="hover:bg-slate-800/50 transition-colors cursor-pointer group"
              >
                <td className="py-3.5 px-3.5">
                  <div className="font-mono font-medium text-white group-hover:text-indigo-400 transition-colors">
                    {txn.txn_reference}
                  </div>
                  <div className="text-[11px] text-slate-400">
                    {new Date(txn.timestamp).toLocaleString([], { dateStyle: 'short', timeStyle: 'short' })}
                  </div>
                </td>
                <td className="py-3.5 px-3.5">
                  <div className="font-mono text-slate-200">{txn.masked_payer_vpa || txn.sender_vpa}</div>
                  <div className="text-[10px] text-slate-500 font-mono">{txn.payer_token}</div>
                </td>
                <td className="py-3.5 px-3.5">
                  <div className="font-mono text-slate-200">{txn.masked_payee_vpa || txn.receiver_vpa}</div>
                  <div className="text-[10px] text-slate-500 font-mono">{txn.payee_token}</div>
                </td>
                <td className="py-3.5 px-3.5 font-bold text-white text-sm">
                  ₹{txn.amount.toLocaleString('en-IN', { minimumFractionDigits: 2 })}
                </td>
                <td className="py-3.5 px-3.5">
                  <span className="inline-flex items-center gap-1 text-[11px] text-slate-300 bg-slate-800 border border-slate-700 px-2 py-0.5 rounded">
                    {getChannelIcon(txn.channel)}
                    <span>{txn.channel}</span>
                  </span>
                </td>
                <td className="py-3.5 px-3.5 text-slate-300">
                  {txn.location_city || txn.city}
                </td>
                <td className="py-3.5 px-3.5">
                  <RiskBadge
                    score={txn.risk_score?.risk_score}
                    tier={txn.risk_score?.risk_tier || 'LOW'}
                    showScore={true}
                  />
                </td>
                <td className="py-3.5 px-3.5">
                  <StatusBadge status={txn.status} />
                </td>
                <td className="py-3.5 px-3.5 text-right">
                  <button className="text-xs font-semibold text-indigo-400 hover:text-white inline-flex items-center gap-1 group-hover:translate-x-0.5 transition-all">
                    <span>Inspect</span>
                    <ArrowRight className="w-3.5 h-3.5" />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Pagination Bar */}
      {activeTotalPages > 1 && (
        <div className="flex items-center justify-between px-4 py-3 bg-slate-900/60 border-t border-slate-700/60 text-xs text-slate-400">
          <div>
            Showing <span className="font-semibold text-white">{startRecord}</span> to{' '}
            <span className="font-semibold text-white">{endRecord}</span> of{' '}
            <span className="font-semibold text-white">{activeTotalCount}</span> transactions
          </div>
          <div className="flex items-center space-x-2">
            <button
              onClick={() => handlePageClick(Math.max(1, activePage - 1))}
              disabled={activePage === 1}
              className="p-1.5 rounded-md bg-slate-800 text-slate-300 disabled:opacity-40 hover:bg-slate-700 transition-colors"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
            <span className="px-2 font-medium text-slate-300">
              Page {activePage} of {activeTotalPages}
            </span>
            <button
              onClick={() => handlePageClick(Math.min(activeTotalPages, activePage + 1))}
              disabled={activePage === activeTotalPages}
              className="p-1.5 rounded-md bg-slate-800 text-slate-300 disabled:opacity-40 hover:bg-slate-700 transition-colors"
            >
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}
    </div>
  );
};
