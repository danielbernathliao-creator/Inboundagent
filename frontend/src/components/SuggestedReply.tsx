import { formatRelativeTime, formatTimestamp } from '../utils/time';

interface SuggestedReplyProps {
  reply: string | null;
  generatedAt: string;
  loading: boolean;
  onRegenerate: () => void;
}

export function SuggestedReply({ reply, generatedAt, loading, onRegenerate }: SuggestedReplyProps) {
  return (
    <div className="rounded-2xl border border-blue-200 bg-blue-50/80 p-4 shadow-sm">
      <div className="flex flex-col gap-3 border-l-4 border-blue-500 pl-4 md:flex-row md:items-start md:justify-between">
        <div className="min-w-0 flex-1 space-y-2">
          <div>
            <p className="text-sm font-semibold text-slate-900">Suggested reply</p>
            <p className="mt-1 text-xs text-slate-500">
              Updated {formatRelativeTime(generatedAt)} · {formatTimestamp(generatedAt)}
            </p>
          </div>
          <div className="rounded-xl bg-white/80 px-4 py-3 text-sm leading-6 whitespace-pre-wrap text-slate-700">
            {reply || 'No reply has been generated yet. Use regenerate to draft one.'}
          </div>
        </div>

        <button
          type="button"
          onClick={onRegenerate}
          disabled={loading}
          className="inline-flex shrink-0 items-center justify-center gap-2 rounded-xl border border-blue-200 bg-white px-3 py-2 text-sm font-medium text-blue-700 transition hover:bg-blue-100 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {loading ? <span className="h-4 w-4 animate-spin rounded-full border-2 border-blue-200 border-t-blue-600" /> : null}
          Regenerate
        </button>
      </div>
    </div>
  );
}
