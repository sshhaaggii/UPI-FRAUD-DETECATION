import React from 'react';
import { OverviewMetrics, RiskTrendPoint, RiskDistributionItem, TransactionItem } from '../types';
import { api } from '../services/api';
import { MetricCards } from '../components/dashboard/MetricCards';
import { RiskTrendChart } from '../components/dashboard/RiskTrendChart';
import { RiskDistribution } from '../components/dashboard/RiskDistribution';
import { RecentActivity } from '../components/dashboard/RecentActivity';
import { LoadingSkeleton } from '../components/common/LoadingSkeleton';
import { ErrorAlert } from '../components/common/ErrorAlert';
import { MOCK_METRICS, MOCK_TREND_DATA, MOCK_RISK_DISTRIBUTION, MOCK_TRANSACTIONS } from '../data/mockData';

interface DashboardPageProps {
  onSelectTransaction: (id: string) => void;
  onViewAllTransactions: () => void;
  onUpdateReviewCount?: (count: number) => void;
}

export const DashboardPage: React.FC<DashboardPageProps> = ({
  onSelectTransaction,
  onViewAllTransactions,
  onUpdateReviewCount,
}) => {
  const [metrics, setMetrics] = React.useState<OverviewMetrics | null>(null);
  const [trends, setTrends] = React.useState<RiskTrendPoint[]>([]);
  const [distribution, setDistribution] = React.useState<RiskDistributionItem[]>([]);
  const [transactions, setTransactions] = React.useState<TransactionItem[]>([]);
  const [loading, setLoading] = React.useState<boolean>(true);
  const [error, setError] = React.useState<string | null>(null);
  const [isDemoFallback, setIsDemoFallback] = React.useState<boolean>(false);

  const loadData = async () => {
    setLoading(true);
    setError(null);
    setIsDemoFallback(false);
    try {
      const [summary, txnsRes] = await Promise.all([
        api.getDashboardSummary(),
        api.getTransactions({ page: 1, page_size: 6, sort_by: 'timestamp_desc' }),
      ]);

      setMetrics({
        total_transactions: summary.total_transactions,
        flagged_fraud_count: summary.flagged_fraud_count,
        review_queue_count: summary.review_queue_pending_count,
        fraud_rate_pct: summary.fraud_rate_pct,
        total_volume: summary.total_volume_inr,
        high_risk_volume: summary.high_risk_volume_inr,
        avg_risk_score: summary.avg_risk_score,
        model_accuracy_auc: summary.model_accuracy_auc,
      });
      setTrends(summary.recent_trends);
      setDistribution(summary.risk_distribution);
      setTransactions(txnsRes.items);

      if (onUpdateReviewCount) {
        onUpdateReviewCount(summary.review_queue_pending_count);
      }
    } catch (err: any) {
      setError(err.message || 'Failed to connect to backend dashboard API.');
    } finally {
      setLoading(false);
    }
  };

  const handleUseDemo = () => {
    setMetrics(MOCK_METRICS);
    setTrends(MOCK_TREND_DATA);
    setDistribution(MOCK_RISK_DISTRIBUTION);
    setTransactions(MOCK_TRANSACTIONS.slice(0, 6));
    setError(null);
    setIsDemoFallback(true);
  };

  React.useEffect(() => {
    loadData();
  }, []);

  if (loading) {
    return <LoadingSkeleton rows={8} />;
  }

  if (error || !metrics) {
    return (
      <ErrorAlert
        message={error || 'Failed to initialize live dashboard data.'}
        onRetry={loadData}
        onUseDemoData={handleUseDemo}
      />
    );
  }

  return (
    <div>
      {isDemoFallback && (
        <div className="mb-4 p-3 bg-amber-500/15 border border-amber-500/30 rounded-lg text-amber-300 text-xs flex items-center justify-between">
          <span>Viewing cached offline demo dataset. Live backend is disconnected.</span>
          <button
            onClick={loadData}
            className="text-xs font-semibold underline hover:text-white"
          >
            Reconnect Live
          </button>
        </div>
      )}

      <MetricCards metrics={metrics} />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        <RiskTrendChart data={trends} />
        <RiskDistribution distribution={distribution} />
      </div>

      <RecentActivity
        transactions={transactions}
        onSelectTransaction={onSelectTransaction}
        onViewAll={onViewAllTransactions}
      />
    </div>
  );
};
