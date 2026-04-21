import type { EmailListResponse, ProcessedEmail, ProcessResponse } from '../types/email';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

type RequestOptions = {
  signal?: AbortSignal;
};

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(init?.headers ?? {})
    },
    ...init
  });

  if (!response.ok) {
    let message = 'Something went wrong while contacting the API.';

    try {
      const payload = await response.json();
      message = payload.detail || payload.message || message;
    } catch {
      if (response.status >= 500) {
        message = 'The backend is unavailable. Try again in a moment.';
      }
    }

    throw new Error(message);
  }

  return response.json() as Promise<T>;
}

export async function fetchEmails(
  params: {
    priority?: string;
    search?: string;
    intent?: string;
    limit?: number;
    offset?: number;
  },
  options: RequestOptions = {}
): Promise<EmailListResponse> {
  const searchParams = new URLSearchParams();

  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') {
      searchParams.set(key, String(value));
    }
  });

  const query = searchParams.toString();
  return request<EmailListResponse>(`/api/emails${query ? `?${query}` : ''}`, {
    signal: options.signal
  });
}

export async function fetchEmailById(id: number, options: RequestOptions = {}): Promise<ProcessedEmail> {
  return request<ProcessedEmail>(`/api/emails/${id}`, {
    signal: options.signal
  });
}

export async function processEmails(options: RequestOptions = {}): Promise<ProcessResponse> {
  return request<ProcessResponse>('/api/emails/process', {
    method: 'POST',
    signal: options.signal
  });
}

export async function generateReply(id: number, options: RequestOptions = {}): Promise<ProcessedEmail> {
  return request<ProcessedEmail>(`/api/emails/${id}/generate-reply`, {
    method: 'POST',
    signal: options.signal
  });
}
