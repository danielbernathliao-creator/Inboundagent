import type { ReactNode } from 'react';
import type { ProcessedEmail } from '../types/email';
import { EmailCard } from './EmailCard';
import { EmailDetail } from './EmailDetail';

interface EmailListProps {
  emails: ProcessedEmail[];
  total: number;
  loading: boolean;
  error: string | null;
  selectedEmailId: number | null;
  filterSummary: string;
  emptyAction?: ReactNode;
  onSelect: (emailId: number) => void;
  onClose: () => void;
  onRetry: () => void;
  onEmailUpdated: (email: ProcessedEmail) => void;
}

function LoadingSkeleton() {
  return (
    <div className="space-y-4">
      {Array.from({ length: 4 }).map((_, index) => (
        <div key={index} className="animate-pulse rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-4 h-5 w-48 rounded bg-slate-200" />
          <div className="mb-3 h-4 w-3/4 rounded bg-slate-200" />
          <div className="space-y-2">
            <div className="h-3 w-full rounded bg-slate-100" />
            <div className="h-3 w-5/6 rounded bg-slate-100" />
          </div>
        </div>
      ))}
    </div>
  );
}

export function EmailList({
  emails,
  total,
  loading,
  error,
  selectedEmailId,
  filterSummary,
  emptyAction,
  onSelect,
  onClose,
  onRetry,
  onEmailUpdated
}: EmailListProps) {
  return (
    <section className="space-y-4">
      <div className="flex flex-col gap-2 rounded-2xl border border-slate-200 bg-white px-5 py-4 shadow-sm md:flex-row md:items-center md:justify-between">
        <div>
          <p className="text-sm font-semibold text-slate-900">
            {total} email{total === 1 ? '' : 's'}
          </p>
          <p className="text-sm text-slate-500">{filterSummary}</p>
        </div>
      </div>

      {loading ? <LoadingSkeleton /> : null}

      {!loading && error ? (
        <div className="rounded-2xl border border-red-200 bg-red-50 px-6 py-10 text-center shadow-sm">
          <p className="text-base font-semibold text-red-700">Unable to load emails</p>
          <p className="mt-2 text-sm text-red-600">{error}</p>
          <button
            type="button"
            onClick={onRetry}
            className="mt-5 inline-flex items-center justify-center rounded-xl bg-red-600 px-4 py-2.5 text-sm font-medium text-white transition hover:bg-red-500"
          >
            Retry
          </button>
        </div>
      ) : null}

      {!loading && !error && emails.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-16 text-center shadow-sm">
          <p className="text-lg font-semibold text-slate-900">No emails found</p>
          <p className="mt-2 text-sm text-slate-500">
            Try adjusting your filters or process a fresh batch of inbound messages.
          </p>
          {emptyAction ? <div className="mt-6 flex justify-center">{emptyAction}</div> : null}
        </div>
      ) : null}

      {!loading && !error && emails.length > 0 ? (
        <div className="space-y-4">
          {emails.map((email) => {
            const expanded = email.id === selectedEmailId;

            return (
              <div key={email.id} className="space-y-3">
                <EmailCard email={email} expanded={expanded} onClick={() => onSelect(email.id)} />
                {expanded ? (
                  <div className="origin-top animate-[fade-in_180ms_ease-out]">
                    <EmailDetail email={email} onClose={onClose} onEmailUpdated={onEmailUpdated} />
                  </div>
                ) : null}
              </div>
            );
          })}
        </div>
      ) : null}
    </section>
  );
}
