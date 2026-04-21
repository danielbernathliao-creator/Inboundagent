interface FilterBarProps {
  search: string;
  priority: string;
  intent: string;
  hasActiveFilters: boolean;
  onSearchChange: (value: string) => void;
  onPriorityChange: (value: string) => void;
  onIntentChange: (value: string) => void;
  onClear: () => void;
}

export function FilterBar({
  search,
  priority,
  intent,
  hasActiveFilters,
  onSearchChange,
  onPriorityChange,
  onIntentChange,
  onClear
}: FilterBarProps) {
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="grid gap-4 md:grid-cols-[minmax(0,1.6fr)_220px_220px_auto] md:items-center">
        <label className="block">
          <span className="mb-2 block text-xs font-semibold uppercase tracking-wide text-slate-500">Search</span>
          <input
            value={search}
            onChange={(event) => onSearchChange(event.target.value)}
            placeholder="Search senders, companies, subjects, or content"
            className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-900 outline-none transition focus:border-slate-400 focus:ring-2 focus:ring-slate-200"
          />
        </label>

        <label className="block">
          <span className="mb-2 block text-xs font-semibold uppercase tracking-wide text-slate-500">Priority</span>
          <select
            value={priority}
            onChange={(event) => onPriorityChange(event.target.value)}
            className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-900 outline-none transition focus:border-slate-400 focus:ring-2 focus:ring-slate-200"
          >
            <option value="">All</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
          </select>
        </label>

        <label className="block">
          <span className="mb-2 block text-xs font-semibold uppercase tracking-wide text-slate-500">Intent</span>
          <select
            value={intent}
            onChange={(event) => onIntentChange(event.target.value)}
            className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-900 outline-none transition focus:border-slate-400 focus:ring-2 focus:ring-slate-200"
          >
            <option value="">All</option>
            <option value="inquiry">Inquiry</option>
            <option value="lead">Lead</option>
            <option value="recruiting">Recruiting</option>
            <option value="spam">Spam</option>
            <option value="other">Other</option>
          </select>
        </label>

        <div className="flex items-end md:justify-end">
          {hasActiveFilters ? (
            <button
              type="button"
              onClick={onClear}
              className="inline-flex w-full items-center justify-center rounded-xl border border-slate-200 px-3 py-2.5 text-sm font-medium text-slate-700 transition hover:border-slate-300 hover:bg-slate-50 md:w-auto"
            >
              Clear filters
            </button>
          ) : null}
        </div>
      </div>
    </section>
  );
}
