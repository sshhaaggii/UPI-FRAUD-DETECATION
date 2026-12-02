import React from 'react';
import { TransactionItem, ReviewQueueItem } from '../types';
import { api } from '../services/api';
import { ReviewQueueTable } from '../components/review/ReviewQueueTable';
import { LoadingSkeleton } from '../components/common/LoadingSkeleton';
import { ErrorAlert } from '../components/common/ErrorAlert';
import { ClipboardCheck, CheckCircle2, Download, RefreshCw } from 'lucide-react';
import { MOCK_TRANSACTIONS } from '../data/mockData';

interface ReviewQueuePageProps {
  onSelectTransaction: (id: string) => void;
  onUpdateReviewCount?: (count: number) => void;
}

export const ReviewQueuePage: React.FC<ReviewQueuePageProps> = ({
  onSelectTransaction,
  onUpdateReviewCount,
}) => {
  const [items, setItems] = React.useState<TransactionItem[]>([]);
  const [loading, setLoading] = React.useState<boolean>(true);
  const [error, setError] = React.useState<string | null>(null);
  const [feedbackMsg, setFeedbackMsg] = React.useState<string | null>(null);
  const [isDemoFallback, setIsDemoFallback] = React.useState<boolean>(false);
  const [isExporting, setIsExporting] = React.useState<boolean>(false);

  // Map backend ReviewQueueItem to displayable TransactionItem
  const mapQueueItemToTxn = (item: ReviewQueueItem): TransactionItem => {
    return {
      id: item.transaction_id,
      txn_reference: item.transaction_summary?.txn_reference || `UPI/CASE/${item.id.slice(0, 8)}`,
      payer_token: `tok_pay_${item.id.slice(0, 8)}`,
      payee_token: `tok_rcv_${item.id.slice(8, 16)}`,
      masked_payer_vpa: item.transaction_summary?.masked_payer_vpa || 'p***@upi',
      masked_payee_vpa: item.transaction_summary?.masked_payee_vpa || 'm***@upi',
      amount: item.transaction_summary?.amount || 0,
      currency: 'INR',
      channel: (item.transaction_summary?.channel || 'P2P') as any,
      location_city: item.transaction_summary?.city || 'Bengaluru',
      timestamp: item.created_at,
      status: 'BLOCKED',
      scenario_type: 'ELEVATED_RISK_ANOMALY',
      risk_score: {
        risk_score: item.risk_score_summary?.risk_score || 85,
        risk_tier: item.severity,
        ml_probability: 0.88,
        rule_score: 50,
        recommendation: (item.risk_score_summary?.recommendation || 'BLOCK') as any,
        triggered_rules: [
          {
            rule_code: 'RULE_ANALYST_QUEUE',
            rule_name: `${item.severity} Risk Triage Required`,
            impact: 45,
            description: item.analyst_notes || 'Auto-flagged for human review'
          }
        ],
        top_factors: [],
        assessed_at: item.created_at,
      },
      review: {
        id: item.id,
        transaction_id: item.transaction_id,
        analyst_id: item.analyst_id,
        analyst_name: item.analyst_name,
        severity: item.severity,
        review_status: item.review_status,
        decision: item.decision,
        priority: item.priority,
        analyst_notes: item.analyst_notes,
        action_taken: item.action_taken,
        reviewed_at: item.reviewed_at,
        created_at: item.created_at,
      }
    };
  };

  const loadQueue = async () => {
    setLoading(true);
    setError(null);
    try {
      const rawQueue = await api.getReviewQueue({ review_status: 'OPEN' });
      const mapped = rawQueue.map(mapQueueItemToTxn);
      setItems(mapped);
      setIsDemoFallback(false);
      if (onUpdateReviewCount) {
        onUpdateReviewCount(mapped.length);
      }
    } catch (err: any) {
      setError(err.message || 'Failed to load analyst review queue from backend API.');
    } finally {
      setLoading(false);
    }
  };

  const handleUseDemo = () => {
    const demoItems = MOCK_TRANSACTIONS.filter(
      t => t.risk_score?.risk_tier === 'HIGH' || t.risk_score?.risk_tier === 'CRITICAL' || t.review?.review_status === 'OPEN'
    );
    setItems(demoItems);
    setError(null);
    setIsDemoFallback(true);
  };

  React.useEffect(() => {
    loadQueue();
  }, []);

  const handleClaim = async (id: string) => {
    const target = items.find(t => t.id === id || t.review?.id === id);
    const reviewId = target?.review?.id || target?.id || id;

    try {
      const res = await api.claimReview(reviewId);
      setFeedbackMsg(res.message || 'Case claimed successfully for active investigation.');
      setTimeout(() => setFeedbackMsg(null), 4000);
      loadQueue();
    } catch (err: any) {
      alert(`Failed to claim case: ${err.message}`);
    }
  };

  const handleQuickDecision = async (id: string, decision: string) => {
    const target = items.find(t => t.id === id || t.review?.id === id);
    const reviewId = target?.review?.id || target?.id || id;

    try {
      await api.submitReviewDecision(reviewId, {
        decision,
        action_taken: decision === 'CONFIRMED_FRAUD' ? 'BLOCK_PAYEE_TOKEN' : 'NONE',
        analyst_notes: `Quick triage determination (${decision}) submitted from review queue.`
      });

      const remaining = items.filter(t => t.id !== id && t.review?.id !== id);
      setItems(remaining);
      if (onUpdateReviewCount) {
        onUpdateReviewCount(remaining.length);
      }

      setFeedbackMsg(`Action '${decision.replace('_', ' ')}' successfully committed to database.`);
      setTimeout(() => setFeedbackMsg(null), 4500);
    } catch (err: any) {
      alert(`Failed to save review decision: ${err.message}`);
    }
  };

  const handleExportOfflineDataset = async () => {
    setIsExporting(true);
    try {
      const dataset = await api.getOfflineEvaluationDataset();
      const blob = new Blob([JSON.stringify(dataset, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `offline_evaluation_dataset_${new Date().toISOString().slice(0, 10)}.json`;
      a.click();
      URL.revokeObjectURL(url);
      setFeedbackMsg(`Exported ${dataset.total_cases} resolved evaluation cases with pre-auth features.`);
      setTimeout(() => setFeedbackMsg(null), 5000);
    } catch (err: any) {
      alert(`Failed to export offline evaluation dataset: ${err.message}`);
    } finally {
      setIsExporting(false);
    }
  };

  return (
    <div>
      <div className="flex flex-col sm:flex-row sm:items-center justify-between mb-4 gap-2">
        <div>
          <h2 className="text-base font-bold text-white flex items-center gap-2">
            <ClipboardCheck className="w-5 h-5 text-indigo-400" />
            <span>Fraud Analyst Review Queue</span>
          </h2>
          <p className="text-xs text-slate-400">
            Triage flagged transactions requiring human intervention before settlement
          </p>
        </div>

        <div className="flex items-center space-x-2">
          <button
            onClick={handleExportOfflineDataset}
            disabled={isExporting}
            className="flex items-center space-x-1.5 text-xs px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 disabled:opacity-50 text-slate-300 border border-slate-700 transition-colors"
            title="Download resolved review cases paired with pre-auth features for offline model retraining"
          >
            <Download className="w-3.5 h-3.5 text-indigo-400" />
            <span>Export Offline Eval Data</span>
          </button>

          <button
            onClick={loadQueue}
            className="flex items-center space-x-1 text-xs px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700 transition-colors"
            title="Refresh review queue"
          >
            <RefreshCw className="w-3.5 h-3.5" />
          </button>

          <div className="text-xs text-slate-400 font-mono ml-1">
            Pending: <span className="text-amber-400 font-bold">{items.length}</span>
          </div>
        </div>
      </div>

      {isDemoFallback && (
        <div className="mb-4 p-3 bg-amber-500/15 border border-amber-500/30 rounded-lg text-amber-300 text-xs flex items-center justify-between">
          <span>Viewing cached offline triage items. Live backend is disconnected.</span>
          <button onClick={loadQueue} className="text-xs font-semibold underline hover:text-white">
            Reconnect Live
          </button>
        </div>
      )}

      {feedbackMsg && (
        <div className="mb-4 p-3 bg-emerald-500/15 border border-emerald-500/30 rounded-lg text-emerald-300 text-xs flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 shrink-0 text-emerald-400" />
          <span>{feedbackMsg}</span>
        </div>
      )}

      {loading ? (
        <LoadingSkeleton rows={6} />
      ) : error ? (
        <ErrorAlert
          message={error}
          onRetry={loadQueue}
          onUseDemoData={handleUseDemo}
        />
      ) : (
        <ReviewQueueTable
          items={items}
          onSelectTransaction={onSelectTransaction}
          onQuickDecision={handleQuickDecision}
          onClaim={handleClaim}
        />
      )}
    </div>
  );
};
