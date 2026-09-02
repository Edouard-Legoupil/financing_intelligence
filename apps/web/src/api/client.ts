// Typed API client.
//
// In production an Entra ID token is attached by the host application. Local
// development uses the backend's `dev` auth mode, which reads identity from
// the X-Test-User / X-Test-Roles headers. The role switcher in the header
// persists these values in localStorage so the same client works across all
// pages.

const BASE = '/api/v1';

export class ApiError extends Error {
  readonly status: number;
  readonly title: string;
  readonly detail: string;
  readonly correlationId?: string;

  constructor(status: number, title: string, detail: string, correlationId?: string) {
    super(detail);
    this.name = 'ApiError';
    this.status = status;
    this.title = title;
    this.detail = detail;
    this.correlationId = correlationId;
  }
}

function authHeaders(): Record<string, string> {
  const user = localStorage.getItem('fi.user') ?? 'analyst@example.com';
  const roles = localStorage.getItem('fi.roles') ?? 'analyst';
  return { 'X-Test-User': user, 'X-Test-Roles': roles };
}

export function getErrorMessage(error: unknown): string {
  if (error instanceof ApiError) return error.detail;
  if (error instanceof Error) return error.message;
  return 'An unexpected error occurred.';
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const res = await fetch(`${BASE}${path}`, init);
  if (res.status === 204) return undefined as T;

  const contentType = res.headers.get('content-type') ?? '';
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const body: any = contentType.includes('application/json') ? await res.json() : null;

  if (!res.ok) {
    const detail = body?.detail ?? `${res.status} ${res.statusText}`;
    throw new ApiError(
      res.status,
      body?.title ?? res.statusText,
      detail,
      body?.correlation_id ?? res.headers.get('x-correlation-id') ?? undefined,
    );
  }
  return body as T;
}

function jsonHeaders(): Record<string, string> {
  return { 'Content-Type': 'application/json', ...authHeaders() };
}

export const api = {
  get<T>(path: string): Promise<T> {
    return request<T>(path, { headers: authHeaders() });
  },
  post<T>(path: string, body?: unknown): Promise<T> {
    return request<T>(path, {
      method: 'POST',
      headers: body === undefined ? authHeaders() : jsonHeaders(),
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  },
  patch<T>(path: string, body: unknown): Promise<T> {
    return request<T>(path, {
      method: 'PATCH',
      headers: jsonHeaders(),
      body: JSON.stringify(body),
    });
  },
  delete<T>(path: string): Promise<T> {
    return request<T>(path, { method: 'DELETE', headers: authHeaders() });
  },
};

export function queryString(
  params: Record<string, string | number | boolean | null | undefined>,
): string {
  const parts: string[] = [];
  for (const [key, value] of Object.entries(params)) {
    if (value === undefined || value === null || value === '') continue;
    parts.push(`${encodeURIComponent(key)}=${encodeURIComponent(String(value))}`);
  }
  return parts.length ? `?${parts.join('&')}` : '';
}
