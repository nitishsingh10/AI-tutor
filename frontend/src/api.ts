import type {
  HealthResponse,
  InteractionResponse,
  ModulesCatalogResponse,
  SandboxRunResult,
  SupportedLanguage,
} from './types';

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? '';

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(init?.headers ?? {}),
    },
    ...init,
  });

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const errBody = await res.json();
      if (typeof errBody?.detail === 'string') {
        detail = errBody.detail;
      }
    } catch {
      // ignore parse errors
    }
    throw new Error(detail);
  }

  return res.json() as Promise<T>;
}

export function fetchHealth(): Promise<HealthResponse> {
  return requestJson<HealthResponse>('/api/health');
}

export function fetchModules(): Promise<ModulesCatalogResponse> {
  return requestJson<ModulesCatalogResponse>('/api/modules');
}

export function createSession(options?: {
  module_id?: string;
  custom_question?: string;
  custom_topic?: string;
}): Promise<InteractionResponse> {
  return requestJson<InteractionResponse>('/api/sessions', {
    method: 'POST',
    body: options ? JSON.stringify(options) : undefined,
  });
}

export function submitInteraction(
  sessionId: string,
  message: string,
  action: 'submit' | 'show_solution' = 'submit',
): Promise<InteractionResponse> {
  const requestId =
    typeof crypto !== 'undefined' && crypto.randomUUID
      ? crypto.randomUUID()
      : `${Date.now()}-${Math.random().toString(36).slice(2)}`;

  return requestJson<InteractionResponse>(`/api/sessions/${sessionId}/interact`, {
    method: 'POST',
    body: JSON.stringify({ message, action, request_id: requestId }),
  });
}

export function resetSession(sessionId: string): Promise<InteractionResponse> {
  return requestJson<InteractionResponse>(`/api/sessions/${sessionId}/reset`, {
    method: 'POST',
  });
}

export function executeSandboxCode(
  language: SupportedLanguage,
  code: string,
  stdin = '',
): Promise<SandboxRunResult> {
  return requestJson<SandboxRunResult>('/api/sandbox/execute', {
    method: 'POST',
    body: JSON.stringify({ language, code, stdin }),
  });
}

export interface BinarySearchCaseResult {
  array: number[];
  target: number;
  expected: number;
  actual: number | null;
  passed: boolean;
  error: string | null;
}

export interface BinarySearchSandboxEvaluation {
  accepted: boolean;
  passed_count: number;
  total_count: number;
  results: BinarySearchCaseResult[];
  error: string | null;
}

export function evaluateBinarySearchSandbox(
  sessionId: string,
  code: string,
): Promise<BinarySearchSandboxEvaluation> {
  return requestJson<BinarySearchSandboxEvaluation>(`/api/sessions/${encodeURIComponent(sessionId)}/sandbox`, {
    method: 'POST',
    body: JSON.stringify({ code }),
  });
}
