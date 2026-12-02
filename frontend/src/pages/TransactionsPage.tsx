import React from 'react';
import { TransactionItem } from '../types';
import { api } from '../services/api';
import { FilterToolbar } from '../components/transactions/FilterToolbar';
import { TransactionsTable } from '../components/transactions/TransactionsTable';
import { LoadingSkeleton } from '../components/common/LoadingSkeleton';
import { ErrorAlert } from '../components/common/ErrorAlert';
import { MOCK_TRANSACTIONS } from '../data/mockData';

interface TransactionsPageProps {
  onSelectTransaction: (id: string) => void;
}

export const TransactionsPage: React.FC<TransactionsPageProps> = ({ onSelectTransaction }) => {
  const [transactions, setTransactions] = React.useState<TransactionItem[]>([]);
  const [totalCount, setTotalCount] = React.useState<number>(0);
  const [totalPages, setTotalPages] = React.useState<number>(1);
  const [currentPage, setCurrentPage] = React.useState<number>(1);
  const [pageSize] = React.useState<number>(12);

  const [loading, setLoading] = React.useState<boolean>(true);
  const [error, setError] = React.useState<string | null>(null);
  const [isDemoFallback, setIsDemoFallback] = React.useState<boolean>(false);

  // Filter & sort states
  const [searchTerm, setSearchTerm] = React.useState('');
  const [selectedTier, setSelectedTier] = React.useState('ALL');
  const [selectedStatus, setSelectedStatus] = React.useState('ALL');
  const [selectedTimeRange, setSelectedTimeRange] = React.useState('ALL');
  const [sortBy, setSortBy] = React.useState('time_desc');

  // Map UI sort keys to backend sort_by parameters
  const getBackendSortParam = (sortKey: string) => {
    switch (sortKey) {
      case 'time_asc': return 'timestamp_asc';
      case 'amount_desc': return 'amount_desc';
      case 'amount_asc': return 'amount_asc';
      default: return 'timestamp_desc';
    }
  };

  const loadData = async (pageToLoad = currentPage) => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getTransactions({
        page: pageToLoad,
        page_size: pageSize,
        search: searchTerm || undefined,
        risk_tier: selectedTier !== 'ALL' ? selectedTier : undefined,
        status: selectedStatus !== 'ALL' ? selectedStatus : undefined,
        sort_by: getBackendSortParam(sortBy),
      });

      setTransactions(res.items);
      setTotalCount(res.total);
      setTotalPages(res.total_pages);
      setCurrentPage(res.page);
      setIsDemoFallback(false);
    } catch (err: any) {
      setError(err.message || 'Failed to load transaction records from backend API.');
    } finally {
      setLoading(false);
    }
  };

  React.useEffect(() => {
    loadData(1);
  }, [searchTerm, selectedTier, selectedStatus, sortBy]);

  const handlePageChange = (newPage: number) => {
    setCurrentPage(newPage);
    loadData(newPage);
  };

  const handleResetFilters = () => {
    setSearchTerm('');
    setSelectedTier('ALL');
    setSelectedStatus('ALL');
    setSelectedTimeRange('ALL');
    setSortBy('time_desc');
  };

  const handleUseDemo = () => {
    setTransactions(MOCK_TRANSACTIONS);
    setTotalCount(MOCK_TRANSACTIONS.length);
    setTotalPages(Math.ceil(MOCK_TRANSACTIONS.length / pageSize));
    setCurrentPage(1);
    setError(null);
    setIsDemoFallback(true);
  };

  return (
    <div>
      <div className="flex flex-col sm:flex-row sm:items-center justify-between mb-4 gap-2">
        <div>
          <h2 className="text-base font-bold text-white">Live Monitored Transactions</h2>
          <p className="text-xs text-slate-400">
            Real-time synthetic stream with server-side multi-dimensional risk filters & pagination
          </p>
        </div>
        <div className="text-xs text-slate-400 font-mono">
          Total Recorded: <span className="text-white font-bold">{totalCount}</span>
        </div>
      </div>

      {isDemoFallback && (
        <div className="mb-4 p-3 bg-amber-500/15 border border-amber-500/30 rounded-lg text-amber-300 text-xs flex items-center justify-between">
          <span>Viewing offline demo sample data. Live database is disconnected.</span>
          <button
            onClick={() => loadData(1)}
            className="text-xs font-semibold underline hover:text-white"
          >
            Reconnect Live
          </button>
        </div>
      )}

      {/* Filter and Search Bar */}
      <FilterToolbar
        searchTerm={searchTerm}
        onSearchChange={setSearchTerm}
        selectedTier={selectedTier}
        onTierChange={setSelectedTier}
        selectedStatus={selectedStatus}
        onStatusChange={setSelectedStatus}
        selectedTimeRange={selectedTimeRange}
        onTimeRangeChange={setSelectedTimeRange}
        sortBy={sortBy}
        onSortByChange={setSortBy}
        onReset={handleResetFilters}
      />

      {/* Main Table or Loading/Error State */}
      {loading ? (
        <LoadingSkeleton rows={10} />
      ) : error ? (
        <ErrorAlert
          message={error}
          onRetry={() => loadData(currentPage)}
          onUseDemoData={handleUseDemo}
        />
      ) : (
        <TransactionsTable
          transactions={transactions}
          onSelectTransaction={onSelectTransaction}
          onResetFilters={handleResetFilters}
          currentPage={currentPage}
          totalPages={totalPages}
          totalCount={totalCount}
          onPageChange={handlePageChange}
        />
      )}
    </div>
  );
};
