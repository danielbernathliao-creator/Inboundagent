import { useState } from 'react';
import type { ProcessResponse } from '../types/email';

interface ProcessButtonProps {
  onProcess: () => Promise<ProcessResponse>;
  onSuccess: (message: string) => void;
  onError: (message: string) => void;
}

export function ProcessButton({ onProcess, onSuccess, onError }: ProcessButtonProps) {
  const [loading, setLoading] = useState(false);

  const handleClick = async () => {
    try {
      setLoading(true);
      const response = await onProcess();
      onSuccess(`Processed ${response.processed} new email${response.processed === 1 ? '' : 's'}`);
    } catch (caughtError) {
      const message = caughtError instanceof Error ? caughtError.message : 'Unable to process emails.';
      onError(message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <button
      type="button"
      onClick={handleClick}
      disabled={loading}
      className="inline-flex items-center justify-center gap-2 rounded-xl bg-slate-950 px-4 py-2.5 text-sm font-medium text-white shadow-sm transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:bg-slate-400"
    >
      {loading ? (
        <>
          <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/30 border-t-white" />
          Processing...
        </>
      ) : (
        'Process New Emails'
      )}
    </button>
  );
}
