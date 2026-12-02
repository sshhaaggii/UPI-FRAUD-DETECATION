import React from 'react';
import { TransactionItem } from '../types';
import { api } from '../services/api';
import { TransactionSummary } from '../components/detail/TransactionSummary';
import { RiskScoreGauge } from '../components/detail/RiskScoreGauge';
import { RuleBreakdown } from '../components/detail/RuleBreakdown';
import { ReviewTimeline } from '../components/detail/ReviewTimeline';
import { LoadingSkeleton } from '../components/common/LoadingSkeleton';
import { ErrorAlert } from '../components/common/ErrorAlert';
import { ArrowLeft, CheckCircle2 } from 'lucide-react';
import { MOCK_TRANSACTIONS } from '../data/mockData';

interface TransactionDetailPageProps {
  transactionId: string;
  onBack: () => void;
}

export const TransactionDetailPage: React.FC<TransactionDetailPageProps> = ({
  transactionId,
  onBack,
}) => {
  const [transaction, setTransaction] = React.useState<TransactionItem | null>(null);
  const [loading, setLoading] = React.useState<boolean>(true);
  const [error, setError] = React.useState<string | null>(null);
  const [isDemoFallback, setIsDemoFallback] = React.useState<boolean>(false);
  const [saveSuccessMsg, setSaveSuccessMsg] = React.useState<string | null>(null);

  const loadDetail = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getTransactionById(transactionId);
      const fullTxn: TransactionItem = {
        ...res.transaction,
        features: res.features || undefined,
        risk_score: res.risk_score || undefined,
        review: res.reviews && res.reviews.length > 0 ? res.reviews[0] : undefined,
      };
      setTransaction(fullTxn);
      setIsDemoFallback(false);
    } catch (err: any) {
      setError(err.message || 'Failed to load transaction audit record from backend.');
    } finally {
      setLoading(false);
    }
  };

  const handleUseDemo = () => {
    const found = MOCK_TRANSACTIONS.find(t => t.id === transactionId) || MOCK_TRANSACTIONS[0];
    setTransaction(found);
    setError(null);
    setIsDemoFallback(true);
  };

  React.useEffect(() => {
    loadDetail();
  }, [transactionId]);

  const handleClaim = async () => {
    if (!transaction) return;
    try {
      const targetId = transaction.review?.id || transaction.id;
      const res = await api.claimReview(targetId);
      setSaveSuccessMsg('Case successfully claimed for investigation.');
      setTimeout(() => setSaveSuccessMsg(null), 4000);
      loadDetail();
    } catch (err: any) {
      alert(`Failed to claim case: ${err.message}`);
    }
  };

  const handleAddNote = async (notes: string) => {
    if (!transaction) return;
    try {
      const targetId = transaction.review?.id || transaction.id;
      await api.addReviewNote(targetId, notes);
      setSaveSuccessMsg('Investigation note logged to immutable audit trail.');
      setTimeout(() => setSaveSuccessMsg(null), 4000);
      loadDetail();
    } catch (err: any) {
      alert(`Failed to add note: ${err.message}`);
    }
  };

  const handleRecordDecision = async (decision: string, notes: string) => {
    if (!transaction) return;
    try {
      const targetId = transaction.review?.id || transaction.id;
      await api.submitReviewDecision(targetId, {
        decision,
        action_taken: decision === 'CONFIRMED_FRAUD' ? 'BLOCK_PAYEE_TOKEN' : 'NONE',
        analyst_notes: notes || `Case marked as ${decision} via audit inspector.`
      });

      setSaveSuccessMsg(`Analyst triage decision '${decision.replace('_', ' ')}' successfully committed to database.`);
      setTimeout(() => setSaveSuccessMsg(null), 5000);
      loadDetail();
    } catch (err: any) {
      alert(`Failed to commit review decision: ${err.message}`);
    }
  };

  if (loading) {
    return <LoadingSkeleton rows={8} />;
  }

  if (error || !transaction) {
    return (
      <div>
        <button onClick={onBack} className="flex items-center gap-1.5 text-xs text-indigo-400 hover:text-white mb-4">
          <ArrowLeft className="w-3.5 h-3.5" /> Back to transactions
        </button>
        <ErrorAlert
          message={error || 'Transaction record not found.'}
          onRetry={loadDetail}
          onUseDemoData={handleUseDemo}
        />
      </div>
    );
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <button
          onClick={onBack}
          className="flex items-center gap-1.5 text-xs font-semibold text-slate-300 hover:text-white px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 transition-colors"
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          <span>Back to Transactions</span>
        </button>
        <span className="text-xs text-slate-400 font-mono">Txn ID: {transaction.id}</span>
      </div>

      {isDemoFallback && (
        <div className="mb-4 p-3 bg-amber-500/15 border border-amber-500/30 rounded-lg text-amber-300 text-xs flex items-center justify-between">
          <span>Viewing cached offline transaction sample. Backend is unreachable.</span>
          <button onClick={loadDetail} className="text-xs font-semibold underline hover:text-white">
            Retry Live Fetch
          </button>
        </div>
      )}

      {saveSuccessMsg && (
        <div className="mb-4 p-3 bg-emerald-500/15 border border-emerald-500/30 rounded-lg text-emerald-300 text-xs flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 shrink-0 text-emerald-400" />
          <span>{saveSuccessMsg}</span>
        </div>
      )}

      <TransactionSummary transaction={transaction} />

      <RiskScoreGauge scoreData={transaction.risk_score} />

      <RuleBreakdown
        triggeredRules={transaction.risk_score?.triggered_rules || []}
        topFactors={transaction.risk_score?.top_factors || []}
      />

      <ReviewTimeline
        review={transaction.review}
        transactionId={transaction.id}
        onRecordDecision={handleRecordDecision}
        onClaim={handleClaim}
        onAddNote={handleAddNote}
        history={transaction.review?.history}
      />
    </div>
  );
};
