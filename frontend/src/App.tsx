import React from 'react';
import { Navbar } from './components/common/Navbar';
import { DisclaimerBanner } from './components/common/DisclaimerBanner';
import { DashboardPage } from './pages/DashboardPage';
import { TransactionsPage } from './pages/TransactionsPage';
import { TransactionDetailPage } from './pages/TransactionDetailPage';
import { ReviewQueuePage } from './pages/ReviewQueuePage';
import { SimulatorPage } from './pages/SimulatorPage';
import { ModelMonitoringPage } from './pages/ModelMonitoringPage';
import { api } from './services/api';

export function App() {
  const [activeTab, setActiveTab] = React.useState<string>('dashboard');
  const [selectedTxnId, setSelectedTxnId] = React.useState<string | null>(null);
  const [reviewCount, setReviewCount] = React.useState<number>(0);

  React.useEffect(() => {
    // Initial fetch of review queue count for top navigation badge
    api.getDashboardSummary()
      .then(summary => setReviewCount(summary.review_queue_pending_count))
      .catch(() => {
        // Leave at 0 if backend isn't ready
      });
  }, []);

  const handleSelectTransaction = (id: string) => {
    setSelectedTxnId(id);
    setActiveTab('detail');
  };

  const handleBackToTransactions = () => {
    setSelectedTxnId(null);
    setActiveTab('transactions');
  };

  return (
    <div className="min-h-screen bg-slate-900 text-slate-100 flex flex-col font-sans">
      {/* Top Navigation */}
      <Navbar
        activeTab={activeTab === 'detail' ? 'transactions' : activeTab}
        onSelectTab={(tab) => {
          setActiveTab(tab);
          if (tab !== 'detail') setSelectedTxnId(null);
        }}
        reviewCount={reviewCount}
      />

      {/* Main Content Area */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6">
        {/* Academic & Non-Accusatory Disclaimer Banner */}
        <DisclaimerBanner />

        {/* View Router */}
        {activeTab === 'dashboard' && (
          <DashboardPage
            onSelectTransaction={handleSelectTransaction}
            onViewAllTransactions={() => setActiveTab('transactions')}
            onUpdateReviewCount={setReviewCount}
          />
        )}

        {activeTab === 'transactions' && (
          <TransactionsPage onSelectTransaction={handleSelectTransaction} />
        )}

        {activeTab === 'detail' && selectedTxnId && (
          <TransactionDetailPage
            transactionId={selectedTxnId}
            onBack={handleBackToTransactions}
          />
        )}

        {activeTab === 'review-queue' && (
          <ReviewQueuePage
            onSelectTransaction={handleSelectTransaction}
            onUpdateReviewCount={setReviewCount}
          />
        )}

        {activeTab === 'simulator' && (
          <SimulatorPage onInspectDetail={handleSelectTransaction} />
        )}

        {activeTab === 'monitoring' && (
          <ModelMonitoringPage />
        )}
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-800 bg-slate-950 py-4 text-center text-xs text-slate-500">
        UPI Fraud Detection & Risk Scoring Engine • Demo Academic Research Prototype • Synthetic Data Only • No live banking connections
      </footer>
    </div>
  );
}

export default App;
