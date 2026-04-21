import type { ProcessedEmail } from '../types/email';

const INTENT_STYLES: Record<ProcessedEmail['intent'], string> = {
  inquiry: 'bg-blue-100 text-blue-800',
  lead: 'bg-purple-100 text-purple-800',
  recruiting: 'bg-indigo-100 text-indigo-800',
  spam: 'bg-gray-100 text-gray-800',
  other: 'bg-slate-100 text-slate-800'
};

interface IntentBadgeProps {
  intent: ProcessedEmail['intent'];
}

export function IntentBadge({ intent }: IntentBadgeProps) {
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-1 text-xs font-medium capitalize ${INTENT_STYLES[intent]}`}>
      {intent}
    </span>
  );
}
