import React from 'react';
import { AnalystReviewData, ReviewHistoryItem } from '../../types';
import {
  UserCheck,
  ShieldCheck,
  XCircle,
  Clock,
  AlertTriangle,
  CheckCircle2,
  HelpCircle,
  Send,
  UserPlus,
  History,
  Lock
} from 'lucide-react';

interface ReviewTimelineProps {
  review?: AnalystReviewData;
  transactionId?: string;
  onRecordDecision?: (decision: string, notes: string) => void;
  onClaim?: () => void;
  onAddNote?: (notes: string) => void;
  history?: ReviewHistoryItem[];
}

export const ReviewTimeline: React.FC<ReviewTimelineProps> = ({
  review,
  transactionId,
  onRecordDecision,
  onClaim,
  onAddNote,
  history = []
}) => {
  const [decisionNotes, setDecisionNotes] = React.useState('');
  const [intermediateNote, setIntermediateNote] = React.useState('');
  const [submittedDecision, setSubmittedDecision] = React.useState<string | null>(review?.decision || null);
  const [isSubmitting, setIsSubmitting] = React.useState(false);

  const handleAction = async (decision: string) => {
    setIsSubmitting(true);
    try {
      setSubmittedDecision(decision);
      if (onRecordDecision) {
        await onRecordDecision(decision, decisionNotes);
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleSendIntermediateNote = async () => {
    if (!intermediateNote.trim() || !onAddNote) return;
    setIsSubmitting(true);
    try {
      await onAddNote(intermediateNote.trim());
      setIntermediateNote('');
    } finally {
      setIsSubmitting(false);
    }
  };

  // Combine review.history if present
  const timelineEvents: ReviewHistoryItem[] = React.useMemo(() => {
    if (history && history.length > 0) return history;
    if (review?.history && review.history.length > 0) return review.history;
    // Fallback basic timeline
    const base: ReviewHistoryItem[] = [
      {
        timestamp: review?.created_at || new Date().toISOString(),
        event_type: 'CASE_FLAGGED',
        actor_username: 'SYSTEM',
        summary: `Flagged for manual investigation (${review?.severity || 'HIGH'} severity).`,
        details: {}
      }
    ];
    if (review?.decision) {
      base.push({
        timestamp: review.reviewed_at || review.updated_at || new Date().toISOString(),
        event_type: 'ANALYST_REVIEW_DECISION',
        actor_username: review.analyst_name || 'Fraud Analyst',
        summary: `Case marked as ${review.decision}.`,
        details: { decision: review.decision }
      });
    }
    return base;
  }, [history, review]);

  return (
    <div className="bg-slate-800/60 border border-slate-700/60 rounded-xl p-5 shadow-sm">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between mb-4 pb-3 border-b border-slate-700/60 gap-2">
        <div>
          <div className="flex items-center space-x-2">
            <History className="w-5 h-5 text-indigo-400" />
            <h3 className="text-sm font-semibold text-white">Analyst Investigation & Case Events</h3>
          </div>
          <p className="text-xs text-slate-400 mt-0.5">
            Audit-tracked triage determinations, investigator notes, and case timeline
          </p>
        </div>

        <div className="flex items-center space-x-2">
          {review?.analyst_name ? (
            <span className="flex items-center space-x-1.5 text-xs px-2.5 py-1 rounded bg-slate-900 text-indigo-300 border border-indigo-500/30 font-medium">
              <UserCheck className="w-3.5 h-3.5 text-indigo-400" />
              <span>Assigned: {review.analyst_name}</span>
            </span>
          ) : (
            <button
              onClick={onClaim}
              className="flex items-center space-x-1 text-xs px-2.5 py-1 rounded bg-indigo-600 hover:bg-indigo-500 text-white font-medium transition-colors"
            >
              <UserPlus className="w-3.5 h-3.5" />
              <span>Claim Case</span>
            </button>
          )}

          <span className="text-xs font-semibold px-2.5 py-1 rounded bg-slate-900 text-slate-300 border border-slate-700">
            Status: {submittedDecision ? 'RESOLVED' : review?.review_status || 'OPEN'}
          </span>
        </div>
      </div>

      {/* Prior Review Events History */}
      <div className="mb-6">
        <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-3 flex items-center gap-1.5">
          <Clock className="w-3.5 h-3.5 text-slate-400" />
          <span>Case Event Trail (Chronological)</span>
        </h4>

        <div className="space-y-3 relative before:absolute before:inset-0 before:left-3.5 before:w-0.5 before:bg-slate-700/60 pl-8">
          {timelineEvents.map((ev, idx) => {
            const isDecision = ev.event_type === 'ANALYST_REVIEW_DECISION';
            const isClaim = ev.event_type === 'ANALYST_REVIEW_CLAIMED';
            const isAssign = ev.event_type === 'ANALYST_REVIEW_ASSIGNED';
            const isNote = ev.event_type === 'ANALYST_REVIEW_NOTE_ADDED';

            return (
              <div key={idx} className="relative group">
                {/* Node icon */}
                <div className={`absolute -left-8 top-1 w-7 h-7 rounded-full flex items-center justify-center border text-[10px] ${
                  isDecision
                    ? 'bg-indigo-900 border-indigo-400 text-indigo-200'
                    : isClaim || isAssign
                    ? 'bg-amber-900 border-amber-400 text-amber-200'
                    : isNote
                    ? 'bg-sky-900 border-sky-400 text-sky-200'
                    : 'bg-slate-900 border-slate-600 text-slate-400'
                }`}>
                  {isDecision ? <CheckCircle2 className="w-3.5 h-3.5" /> :
                   isClaim || isAssign ? <UserCheck className="w-3.5 h-3.5" /> :
                   isNote ? <Send className="w-3.5 h-3.5" /> :
                   <Clock className="w-3.5 h-3.5" />}
                </div>

                <div className="bg-slate-900/60 p-3 rounded-lg border border-slate-800 text-xs">
                  <div className="flex items-center justify-between mb-1">
                    <span className="font-semibold text-white">
                      {ev.actor_username ? `${ev.actor_username}` : 'System'}
                    </span>
                    <span className="text-[11px] text-slate-500 font-mono">
                      {new Date(ev.timestamp).toLocaleString([], {
                        month: 'short',
                        day: 'numeric',
                        hour: '2-digit',
                        minute: '2-digit'
                      })}
                    </span>
                  </div>
                  <p className="text-slate-300 leading-relaxed">{ev.summary}</p>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Case Notes & Add Note Form */}
      {review?.analyst_notes && (
        <div className="mb-5 p-3.5 bg-slate-900/80 rounded-lg border border-slate-700/70 text-xs">
          <div className="text-slate-400 font-semibold mb-1 uppercase tracking-wider text-[11px]">
            Accumulated Investigation Notes
          </div>
          <div className="text-slate-200 whitespace-pre-wrap leading-relaxed font-sans">
            {review.analyst_notes}
          </div>
        </div>
      )}

      {/* Append Note Box */}
      {!submittedDecision && onAddNote && (
        <div className="mb-5 p-3 bg-slate-900/40 rounded-lg border border-slate-700/50">
          <label className="block text-xs font-medium text-slate-300 mb-1.5">
            Append Investigation Note (Without Closing Case):
          </label>
          <div className="flex gap-2">
            <input
              type="text"
              value={intermediateNote}
              onChange={(e) => setIntermediateNote(e.target.value)}
              placeholder="e.g. Contacted user via SMS verification; awaiting response..."
              className="flex-1 bg-slate-900 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500"
            />
            <button
              onClick={handleSendIntermediateNote}
              disabled={!intermediateNote.trim() || isSubmitting}
              className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-slate-800 hover:bg-slate-700 disabled:opacity-50 text-indigo-300 border border-indigo-500/30 flex items-center gap-1.5 transition-colors"
            >
              <Send className="w-3.5 h-3.5" />
              <span>Log Note</span>
            </button>
          </div>
        </div>
      )}

      {/* Resolved Decision State */}
      {submittedDecision && (
        <div className="p-4 bg-emerald-500/10 border border-emerald-500/30 rounded-lg text-emerald-300 text-xs flex items-center justify-between">
          <div className="flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
            <span>
              Final Determination Recorded: <strong>{submittedDecision.replace('_', ' ')}</strong>.
            </span>
          </div>
          <div className="flex items-center gap-1 text-[11px] text-slate-400">
            <Lock className="w-3 h-3 text-slate-400" />
            <span>Authorization Score Immutable</span>
          </div>
        </div>
      )}

      {/* Three-Choice Determination Controls */}
      {!submittedDecision && (
        <div className="pt-4 border-t border-slate-700/60">
          <div className="flex items-center justify-between mb-2">
            <label className="text-xs font-semibold text-slate-200">
              Record Final Investigation Determination:
            </label>
            <span className="text-[11px] text-slate-400 flex items-center gap-1">
              <Lock className="w-3 h-3 text-slate-500" />
              Does not rescore original transaction retroactively
            </span>
          </div>

          <textarea
            rows={2}
            value={decisionNotes}
            onChange={(e) => setDecisionNotes(e.target.value)}
            placeholder="Document case resolution reason (e.g. Cardholder confirmed SIM swap takeover; beneficiary quarantined)..."
            className="w-full bg-slate-900 border border-slate-700 rounded-lg p-3 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500 transition-colors mb-3"
          />

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
            {/* 1. Confirmed Fraud */}
            <button
              onClick={() => handleAction('CONFIRMED_FRAUD')}
              disabled={isSubmitting}
              className="flex items-center justify-center gap-1.5 px-3 py-2.5 rounded-lg text-xs font-semibold bg-rose-500/20 hover:bg-rose-500/30 disabled:opacity-50 text-rose-300 border border-rose-500/40 transition-colors"
            >
              <XCircle className="w-4 h-4 text-rose-400" />
              <span>Confirmed Fraud</span>
            </button>

            {/* 2. Legitimate */}
            <button
              onClick={() => handleAction('LEGITIMATE')}
              disabled={isSubmitting}
              className="flex items-center justify-center gap-1.5 px-3 py-2.5 rounded-lg text-xs font-semibold bg-emerald-500/20 hover:bg-emerald-500/30 disabled:opacity-50 text-emerald-300 border border-emerald-500/40 transition-colors"
            >
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
              <span>Legitimate</span>
            </button>

            {/* 3. Inconclusive */}
            <button
              onClick={() => handleAction('INCONCLUSIVE')}
              disabled={isSubmitting}
              className="flex items-center justify-center gap-1.5 px-3 py-2.5 rounded-lg text-xs font-semibold bg-amber-500/20 hover:bg-amber-500/30 disabled:opacity-50 text-amber-300 border border-amber-500/40 transition-colors"
            >
              <HelpCircle className="w-4 h-4 text-amber-400" />
              <span>Inconclusive</span>
            </button>
          </div>
        </div>
      )}
    </div>
  );
};
