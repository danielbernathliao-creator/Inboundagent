import { IntentBadge } from './IntentBadge';
import { PriorityBadge } from './PriorityBadge';
import type { ProcessedEmail } from '../types/email';
import { formatRelativeTime } from '../utils/time';

interface EmailCardProps {
  email: ProcessedEmail;
  expanded: boolean;
  onClick: () => void;
}

export function EmailCard({ email, expanded, onClick }: EmailCardProps) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`w-full rounded-2xl border bg-white p-5 text-left shadow-sm transition hover:-translate-y-0.5 hover:shadow-md ${
        expanded ? 'border-slate-300 shadow-md ring-1 ring-slate-200' : 'border-slate-200'
      }`}
    >
      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div className="min-w-0 flex-1 space-y-3">
          <div className="space-y-1">
            <p className="text-base font-semibold text-slate-950">
              {email.sender_name}
              {email.company ? <span className="font-normal text-slate-500"> ({email.company})</span> : null}
            </p>
            <p className="truncate text-sm font-medium text-slate-800">{email.subject}</p>
          </div>
          <p className="[display:-webkit-box] overflow-hidden text-sm leading-6 text-slate-600 [-webkit-box-orient:vertical] [-webkit-line-clamp:2]">
            {email.key_information}
          </p>
        </div>

        <div className="flex shrink-0 flex-col items-start gap-3 lg:items-end">
          <div className="flex flex-wrap items-center gap-2">
            <PriorityBadge priority={email.priority} />
            <IntentBadge intent={email.intent} />
          </div>
          <p className="text-xs font-medium text-slate-500">Processed {formatRelativeTime(email.processed_at)}</p>
        </div>
      </div>
    </button>
  );
}
