import React from 'react';
import { AlertCircle, RefreshCw, Database } from 'lucide-react';

interface ErrorAlertProps {
  message: string;
  onRetry?: () => void;
  onUseDemoData?: () => void;
}

export const ErrorAlert: React.FC<ErrorAlertProps> = ({ message, onRetry, onUseDemoData }) => {
  return (
    <div className="p-4 bg-rose-500/10 border border-rose-500/30 rounded-xl text-rose-300 flex flex-col sm:flex-row sm:items-center justify-between gap-4 my-4">
      <div className="flex items-start sm:items-center gap-3">
        <AlertCircle className="w-5 h-5 shrink-0 text-rose-400 mt-0.5 sm:mt-0" />
        <div>
          <div className="text-xs font-bold uppercase tracking-wider text-rose-400">Backend Connection Error</div>
          <span className="text-sm text-slate-200">{message}</span>
        </div>
      </div>
      <div className="flex items-center gap-2 self-end sm:self-auto shrink-0">
        {onUseDemoData && (
          <button
            onClick={onUseDemoData}
            className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700 rounded-lg transition-colors"
            title="Load local demo data without live backend connection"
          >
            <Database className="w-3.5 h-3.5 text-amber-400" />
            <span>Load Offline Demo</span>
          </button>
        )}
        {onRetry && (
          <button
            onClick={onRetry}
            className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold bg-rose-500/20 hover:bg-rose-500/30 border border-rose-500/40 rounded-lg transition-colors text-white"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            <span>Retry Connection</span>
          </button>
        )}
      </div>
    </div>
  );
};
