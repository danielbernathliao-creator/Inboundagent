import { useEffect, useMemo, useState } from 'react';
import './App.css';
import { EmailList } from './components/EmailList';
import { FilterBar } from './components/FilterBar';
import { Layout } from './components/Layout';
import { ProcessButton } from './components/ProcessButton';
import { useEmails } from './hooks/useEmails';

interface ToastState {
  tone: 'success' | 'error';
  message: string;
}

function App() {
  const {
    emails,
    total,
    loading,
    error,
    filters,
    hasActiveFilters,
    setSearch,
    setPriority,
    setIntent,
    clearFilters,
    refreshEmails,
    processNewEmails,
    updateEmail
  } = useEmails();
  const [selectedEmailId, setSelectedEmailId] = useState<number | null>(null);
  const [toast, setToast] = useState<ToastState | null>(null);

  useEffect(() => {
    if (!selectedEmailId) {
      return;
    }

    const stillExists = emails.some((email) => email.id === selectedEmailId);

    if (!stillExists) {
      setSelectedEmailId(null);
    }
  }, [emails, selectedEmailId]);

  useEffect(() => {
    if (!toast) {
      return;
    }

    const timeout = window.setTimeout(() => setToast(null), 3500);
    return () => window.clearTimeout(timeout);
  }, [toast]);

  const filterSummary = useMemo(() => {
    const labels = ['Showing latest processed emails'];

    if (filters.priority) {
      labels.push(`${filters.priority} priority`);
    }

    if (filters.intent) {
      labels.push(`${filters.intent} intent`);
    }

    if (filters.search.trim()) {
      labels.push(`matching “${filters.search.trim()}”`);
    }

    return labels.join(' · ');
  }, [filters.intent, filters.priority, filters.search]);

  return (
    <Layout
      headerAction={
        <ProcessButton
          onProcess={processNewEmails}
          onSuccess={(message) => setToast({ tone: 'success', message })}
          onError={(message) => setToast({ tone: 'error', message })}
        />
      }
    >
      <div className="space-y-6">
        <FilterBar
          search={filters.search}
          priority={filters.priority}
          intent={filters.intent}
          hasActiveFilters={hasActiveFilters}
          onSearchChange={setSearch}
          onPriorityChange={setPriority}
          onIntentChange={setIntent}
          onClear={clearFilters}
        />

        <EmailList
          emails={emails}
          total={total}
          loading={loading}
          error={error}
          selectedEmailId={selectedEmailId}
          filterSummary={filterSummary}
          emptyAction={
            <ProcessButton
              onProcess={processNewEmails}
              onSuccess={(message) => setToast({ tone: 'success', message })}
              onError={(message) => setToast({ tone: 'error', message })}
            />
          }
          onSelect={(emailId) => setSelectedEmailId((current) => (current === emailId ? null : emailId))}
          onClose={() => setSelectedEmailId(null)}
          onRetry={refreshEmails}
          onEmailUpdated={updateEmail}
        />
      </div>

      {toast ? (
        <div className="pointer-events-none fixed right-6 top-6 z-50 flex justify-end">
          <div
            className={`pointer-events-auto rounded-xl px-4 py-3 text-sm font-medium shadow-lg ${
              toast.tone === 'success' ? 'bg-slate-950 text-white' : 'bg-red-600 text-white'
            }`}
          >
            {toast.message}
          </div>
        </div>
      ) : null}
    </Layout>
  );
}

export default App;
