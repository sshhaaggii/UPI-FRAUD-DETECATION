import React from 'react';
import { Search, Filter, X, ArrowUpDown } from 'lucide-react';
import { RiskTier, TransactionStatus } from '../../types';

interface FilterToolbarProps {
  searchTerm: string;
  onSearchChange: (val: string) => void;
  selectedTier: string;
  onTierChange: (tier: string) => void;
  selectedStatus: string;
  onStatusChange: (status: string) => void;
  selectedTimeRange: string;
  onTimeRangeChange: (range: string) => void;
  sortBy: string;
  onSortByChange: (sort: string) => void;
  onReset: () => void;
}

export const FilterToolbar: React.FC<FilterToolbarProps> = ({
  searchTerm,
  onSearchChange,
  selectedTier,
  onTierChange,
  selectedStatus,
  onStatusChange,
  selectedTimeRange,
  onTimeRangeChange,
  sortBy,
  onSortByChange,
  onReset,
}) => {
  const isFiltered = searchTerm || selectedTier !== 'ALL' || selectedStatus !== 'ALL' || selectedTimeRange !== 'ALL';

  return (
    <div className="bg-slate-800/60 border border-slate-700/60 rounded-xl p-4 mb-5 shadow-sm space-y-3">
      <div className="flex flex-col sm:flex-row items-center gap-3">
        {/* Search input */}
        <div className="relative flex-1 w-full">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            placeholder="Search by reference, payer VPA, payee VPA, or city..."
            value={searchTerm}
            onChange={(e) => onSearchChange(e.target.value)}
            className="w-full bg-slate-900 border border-slate-700 rounded-lg pl-9 pr-4 py-2 text-xs text-white placeholder-slate-400 focus:outline-none focus:border-indigo-500 transition-colors"
          />
          {searchTerm && (
            <button
              onClick={() => onSearchChange('')}
              className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-white"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          )}
        </div>

        {/* Sort Select */}
        <div className="flex items-center gap-2 w-full sm:w-auto">
          <ArrowUpDown className="w-3.5 h-3.5 text-slate-400 shrink-0" />
          <select
            value={sortBy}
            onChange={(e) => onSortByChange(e.target.value)}
            aria-label="Sort transactions"
            className="bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-indigo-500 w-full sm:w-auto"
          >
            <option value="time_desc">Newest First</option>
            <option value="time_asc">Oldest First</option>
            <option value="score_desc">Highest Risk Score</option>
            <option value="score_asc">Lowest Risk Score</option>
            <option value="amount_desc">Highest Amount</option>
            <option value="amount_asc">Lowest Amount</option>
          </select>
        </div>
      </div>

      {/* Filter Chips / Dropdowns */}
      <div className="flex flex-wrap items-center gap-2 pt-1 border-t border-slate-700/40 text-xs">
        <div className="flex items-center gap-1.5 text-slate-400 mr-1">
          <Filter className="w-3 h-3" />
          <span>Filters:</span>
        </div>

        {/* Time Range */}
        <select
          value={selectedTimeRange}
          onChange={(e) => onTimeRangeChange(e.target.value)}
          aria-label="Filter by time range"
          className="bg-slate-900 border border-slate-700 rounded-md px-2.5 py-1 text-slate-300 focus:outline-none focus:border-indigo-500"
        >
          <option value="ALL">All Time</option>
          <option value="1H">Past 1 Hour</option>
          <option value="24H">Past 24 Hours</option>
          <option value="7D">Past 7 Days</option>
        </select>

        {/* Risk Band */}
        <select
          value={selectedTier}
          onChange={(e) => onTierChange(e.target.value)}
          aria-label="Filter by risk band"
          className="bg-slate-900 border border-slate-700 rounded-md px-2.5 py-1 text-slate-300 focus:outline-none focus:border-indigo-500"
        >
          <option value="ALL">All Risk Bands</option>
          <option value="LOW">Low (0 - 29)</option>
          <option value="MEDIUM">Medium (30 - 69)</option>
          <option value="HIGH">High (70 - 89)</option>
          <option value="CRITICAL">Critical (90 - 100)</option>
        </select>

        {/* Status */}
        <select
          value={selectedStatus}
          onChange={(e) => onStatusChange(e.target.value)}
          aria-label="Filter by transaction status"
          className="bg-slate-900 border border-slate-700 rounded-md px-2.5 py-1 text-slate-300 focus:outline-none focus:border-indigo-500"
        >
          <option value="ALL">All Statuses</option>
          <option value="APPROVED">Approved</option>
          <option value="CHALLENGED_OTP">OTP Challenge</option>
          <option value="BLOCKED">Blocked</option>
        </select>

        {/* Reset Filter Button */}
        {isFiltered && (
          <button
            onClick={onReset}
            className="flex items-center gap-1 text-rose-400 hover:text-rose-300 px-2.5 py-1 rounded-md bg-rose-500/10 border border-rose-500/20 transition-colors"
          >
            <X className="w-3 h-3" />
            <span>Reset Filters</span>
          </button>
        )}
      </div>
    </div>
  );
};
