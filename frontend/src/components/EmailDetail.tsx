import { useEffect, useMemo, useState } from 'react';
import { fetchEmailById, generateReply } from '../api/client';
import type { ProcessedEmail } from '../types/email';
import { formatRelativeTime, formatTimestamp } from '../utils/time';
import { IntentBadge } from './IntentBadge';
import { PriorityBadge } from './PriorityBadge';
import { SuggestedReply } from './SuggestedReply';

interface EmailDetailProps {
  email: ProcessedEmail;
  onClose: () => void;
  onEmailUpdated: (email: ProcessedEmail) => void;
}

export function EmailDetail({ email, onClose, onEmailUpdated }: EmailDetailProps) {
  const [detail, setDetail] = useState(email);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [regenerating, setRegenerating] = useState(false);

  useEffect(() => {
    setDetail(email);
    setLoading(true);
    setError(null);

    const controller = new AbortController();

    async function loadDetail() {
      try {
        const nextEmail = await fetchEmailById(email.id, { signal: controller.signal });
        setDetail(nextEmail);
        onEmailUpdated(nextEmail);
      } catch (caughtError) {
        if (controller.signal.aborted) {
          return;
        }

        const message = caughtError instanceof Error ? caughtError.message : 'Unable to load the full email.';
        setError(message);
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      }
    }

    void loadDetail();

    return () => controller.abort();
  }, [email, onEmailUpdated]);

  const handleRegenerate = async () => {
    try {
      setRegenerating(true);
      setError(null);
      const nextEmail = await generateReply(detail.id);
      setDetail(nextEmail);
      onEmailUpdated(nextEmail);
    } catch (caughtError) {
      const message = caughtError instanceof Error ? caughtError.message : 'Unable to regenerate the reply.';
      setError(message);
    } finally {
      setRegenerating(false);
    }
  };

  const bodyContent = useMemo(() => detail.body || 'No email body available.', [detail.body]);

  return (
    <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm transition-all duration-200">
      <div className="flex flex-col gap-4 border-b border-slate-200 px-5 py-4 lg:flex-row lg:items-start lg:justify-between">
        <div className="space-y-3">
          <div className="flex flex-wrap items-center gap-2">
            <PriorityBadge priority={detail.priority} />
            <IntentBadge intent={detail.intent} />
          </div>
          <div>
            <p className="text-lg font-semibold text-slate-950">{detail.subject}</p>
            <p className="mt-2 text-sm text-slate-600">
              {detail.sender_name} · {detail.from_email}
              {detail.company ? ` · ${detail.company}` : ''}
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={onClose}
          className="inline-flex items-center justify-center rounded-xl border border-slate-200 px-3 py-2 text-sm font-medium text-slate-700 transition hover:bg-slate-50"
        >
          Close
        </button>
      </div>

      <div className="grid gap-6 px-5 py-5 xl:grid-cols-[minmax(0,1.3fr)_340px]">
        <div className="space-y-6">
          {error ? (
            <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>
          ) : null}

          <section className="space-y-3">
            <div className="flex items-center justify-between">
              <p className="text-sm font-semibold uppercase tracking-wide text-slate-500">Email body</p>
              {loading ? <span className="text-xs text-slate-400">Refreshing details…</span> : null}
            </div>
            <div className="rounded-2xl border border-slate-200 bg-slate-50 px-4 py-4 text-sm leading-6 whitespace-pre-wrap text-slate-700">
              {bodyContent}
            </div>
          </section>

          <section className="space-y-3">
            <p className="text-sm font-semibold uppercase tracking-wide text-slate-500">Key information</p>
            <div className="rounded-2xl border border-slate-200 bg-white px-4 py-4 text-sm leading-6 text-slate-700">
              {detail.key_information}
            </div>
          </section>
        </div>

        <aside className="space-y-4">
          <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
            <p className="text-sm font-semibold text-slate-900">Metadata</p>
            <dl className="mt-4 space-y-3 text-sm text-slate-600">
              <div className="flex items-start justify-between gap-4">
                <dt className="text-slate-500">Message ID</dt>
                <dd className="max-w-[210px] break-all text-right text-slate-700">{detail.message_id}</dd>
              </div>
              <div className="flex items-start justify-between gap-4">
                <dt className="text-slate-500">Received</dt>
                <dd className="text-right text-slate-700">{formatTimestamp(detail.created_at)}</dd>
              </div>
              <div className="flex items-start justify-between gap-4">
                <dt className="text-slate-500">Processed</dt>
                <dd className="text-right text-slate-700">
                  {formatRelativeTime(detail.processed_at)} · {formatTimestamp(detail.processed_at)}
                </dd>
              </div>
            </dl>
          </div>

          <SuggestedReply
            reply={detail.suggested_reply}
            generatedAt={detail.processed_at}
            loading={regenerating}
            onRegenerate={handleRegenerate}
          />
        </aside>
      </div>
    </div>
  );
}
