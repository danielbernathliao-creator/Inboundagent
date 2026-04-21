import { useCallback, useEffect, useMemo, useState } from 'react';
import { fetchEmails, processEmails } from '../api/client';
import type { ProcessResponse, ProcessedEmail } from '../types/email';

type EmailFilters = {
  search: string;
  priority: string;
  intent: string;
  limit: number;
  offset: number;
};

const DEFAULT_FILTERS: EmailFilters = {
  search: '',
  priority: '',
  intent: '',
  limit: 50,
  offset: 0
};

function readFiltersFromUrl(): EmailFilters {
  if (typeof window === 'undefined') {
    return DEFAULT_FILTERS;
  }

  const params = new URLSearchParams(window.location.search);

  return {
    ...DEFAULT_FILTERS,
    search: params.get('search') ?? '',
    priority: params.get('priority') ?? '',
    intent: params.get('intent') ?? ''
  };
}

export function useEmails() {
  const [emails, setEmails] = useState<ProcessedEmail[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [filters, setFilters] = useState<EmailFilters>(() => readFiltersFromUrl());
  const [debouncedSearch, setDebouncedSearch] = useState(filters.search);
  const [reloadToken, setReloadToken] = useState(0);

  useEffect(() => {
    const timeout = window.setTimeout(() => {
      setDebouncedSearch(filters.search.trim());
    }, 300);

    return () => window.clearTimeout(timeout);
  }, [filters.search]);

  useEffect(() => {
    if (typeof window === 'undefined') {
      return;
    }

    const params = new URLSearchParams();

    if (debouncedSearch) {
      params.set('search', debouncedSearch);
    }

    if (filters.priority) {
      params.set('priority', filters.priority);
    }

    if (filters.intent) {
      params.set('intent', filters.intent);
    }

    const query = params.toString();
    const nextUrl = `${window.location.pathname}${query ? `?${query}` : ''}`;
    window.history.replaceState({}, '', nextUrl);
  }, [debouncedSearch, filters.intent, filters.priority]);

  useEffect(() => {
    const controller = new AbortController();

    async function loadEmails() {
      setLoading(true);
      setError(null);

      try {
        const response = await fetchEmails(
          {
            priority: filters.priority || undefined,
            search: debouncedSearch || undefined,
            intent: filters.intent || undefined,
            limit: filters.limit,
            offset: filters.offset
          },
          { signal: controller.signal }
        );

        setEmails(response.emails);
        setTotal(response.total);
      } catch (caughtError) {
        if (controller.signal.aborted) {
          return;
        }

        const message = caughtError instanceof Error ? caughtError.message : 'Unable to load emails.';
        setError(message);
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      }
    }

    void loadEmails();

    return () => controller.abort();
  }, [debouncedSearch, filters.intent, filters.limit, filters.offset, filters.priority, reloadToken]);

  const setSearch = useCallback((search: string) => {
    setFilters((current) => ({
      ...current,
      search,
      offset: 0
    }));
  }, []);

  const setPriority = useCallback((priority: string) => {
    setFilters((current) => ({
      ...current,
      priority,
      offset: 0
    }));
  }, []);

  const setIntent = useCallback((intent: string) => {
    setFilters((current) => ({
      ...current,
      intent,
      offset: 0
    }));
  }, []);

  const clearFilters = useCallback(() => {
    setFilters(DEFAULT_FILTERS);
    setDebouncedSearch('');
  }, []);

  const refreshEmails = useCallback(() => {
    setReloadToken((value) => value + 1);
  }, []);

  const processNewEmails = useCallback(async (): Promise<ProcessResponse> => {
    const response = await processEmails();
    setReloadToken((value) => value + 1);
    return response;
  }, []);

  const updateEmail = useCallback((nextEmail: ProcessedEmail) => {
    setEmails((current) => current.map((email) => (email.id === nextEmail.id ? nextEmail : email)));
  }, []);

  const hasActiveFilters = useMemo(
    () => Boolean(filters.search.trim() || filters.priority || filters.intent),
    [filters.intent, filters.priority, filters.search]
  );

  return {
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
  };
}
