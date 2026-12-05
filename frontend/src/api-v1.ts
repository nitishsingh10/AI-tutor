import type {
  ApiLanguage, AuthTokenResponse, CategorySummary, CodeRunResponse, LearningMode,
  LearningSession, LessonDetail, LessonSummary, LanguagesResponse, MessagesList, ProblemDetail,
  ProblemSummary, ProgressSummary, Recommendation, SimulationTrace, SubmissionResponse, TopicDetail,
  TopicSummary, TopicVisualization, TutorMessage, UserProfile,
} from './types-v1';

const API_BASE = `${(import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/$/, '')}/api/v1`;
const TOKEN_KEY = 'tracelab.access_token';

export class ApiError extends Error {
  constructor(public status: number, public code: string, message: string) {
    super(message);
    this.name = 'ApiError';
  }
}

export function getToken(): string | null {
  return window.localStorage.getItem(TOKEN_KEY);
}

function saveToken(token: string) {
  window.localStorage.setItem(TOKEN_KEY, token);
}

function clearToken() {
  window.localStorage.removeItem(TOKEN_KEY);
}

async function request<T>(path: string, init: RequestInit = {}, token = getToken()): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set('Accept', 'application/json');
  if (init.body !== undefined) headers.set('Content-Type', 'application/json');
  if (token) headers.set('Authorization', `Bearer ${token}`);

  const response = await fetch(`${API_BASE}${path}`, { ...init, headers });
  const body = await response.json().catch(() => null) as { success?: boolean; data?: T; error?: { code?: string; message?: string } } | null;
  if (!response.ok || !body?.success) {
    if (response.status === 401 && token === getToken()) clearToken();
    throw new ApiError(response.status, body?.error?.code ?? 'HTTP_ERROR', body?.error?.message ?? `Request failed (${response.status})`);
  }
  return body.data as T;
}

export async function createGuest(): Promise<{ token: string; user: UserProfile }> {
  const auth = await request<AuthTokenResponse>('/auth/guest', {
    method: 'POST',
    body: JSON.stringify({ display_name: 'Guest Learner', preferred_language: 'python', learner_level: 'beginner' }),
  }, null);
  saveToken(auth.access_token);
  return { token: auth.access_token, user: auth.user };
}

export async function loadIdentity(): Promise<UserProfile> {
  const cached = getToken();
  if (cached) {
    try { return await request<UserProfile>('/auth/me'); } catch { clearToken(); }
  }
  return (await createGuest()).user;
}

export const listCategories = () => request<CategorySummary[]>('/categories', {}, null);
export const listTopics = (query = 'sort_by=recommended&page=1&page_size=200') => request<TopicSummary[]>(`/topics?${query}`, {}, null);
export const getTopic = (id: string) => request<TopicDetail>(`/topics/${encodeURIComponent(id)}`, {}, null);
export const listLessons = (topicId: string) => request<LessonSummary[]>(`/topics/${encodeURIComponent(topicId)}/lessons`, {}, null);
export const getLesson = (lessonId: string) => request<LessonDetail>(`/lessons/${encodeURIComponent(lessonId)}`, {}, null);
export const listProblems = (topicId: string) => request<ProblemSummary[]>(`/topics/${encodeURIComponent(topicId)}/problems`, {}, null);
export const getProblem = (problemId: string) => request<ProblemDetail>(`/problems/${encodeURIComponent(problemId)}`, {}, null);
export const getTopicVisualization = (topicId: string) => request<TopicVisualization>(`/topics/${encodeURIComponent(topicId)}/visualization`, {}, null);
export const getProgress = () => request<ProgressSummary>('/users/me/progress');
export const getRecommendations = () => request<Recommendation[]>('/users/me/recommendations');
export const listSessions = () => request<LearningSession[]>('/sessions?page=1&page_size=20');
export const getSession = (id: string) => request<LearningSession>(`/sessions/${encodeURIComponent(id)}`);
export const getMessages = (id: string) => request<MessagesList>(`/sessions/${encodeURIComponent(id)}/messages`);
export const getSimulation = (id: string) => request<SimulationTrace>(`/simulations/${encodeURIComponent(id)}`);
export const getLanguages = () => request<LanguagesResponse>('/code/languages', {}, null);

export function createSession(input: {
  topic_id?: string | null; custom_topic?: string | null; custom_question?: string | null;
  language?: ApiLanguage; learner_level?: 'beginner' | 'intermediate' | 'advanced';
  learning_mode?: LearningMode; current_lesson_id?: string | null;
}) {
  return request<LearningSession>('/sessions', { method: 'POST', body: JSON.stringify(input) });
}

export function startLesson(sessionId: string, lessonId: string) {
  return request(`/sessions/${encodeURIComponent(sessionId)}/lessons/${encodeURIComponent(lessonId)}/start`, { method: 'POST' });
}

export function completeLesson(sessionId: string, lessonId: string) {
  return request(`/sessions/${encodeURIComponent(sessionId)}/lessons/${encodeURIComponent(lessonId)}/complete`, { method: 'POST' });
}

export function completeSession(sessionId: string) {
  return request<LearningSession>(`/sessions/${encodeURIComponent(sessionId)}/complete`, { method: 'POST' });
}

export function resetSession(sessionId: string) {
  return request<LearningSession>(`/sessions/${encodeURIComponent(sessionId)}/reset`, { method: 'POST' });
}

export function createSimulation(topicId: string, sessionId: string, inputData: Record<string, unknown>) {
  return request<SimulationTrace>('/simulations', {
    method: 'POST', body: JSON.stringify({ topic_id: topicId, session_id: sessionId, input_data: inputData }),
  });
}

export function stepSimulation(simulationId: string, direction: 'forward' | 'backward' | 'goto', stepIndex?: number) {
  return request<SimulationTrace>(`/simulations/${encodeURIComponent(simulationId)}/step`, {
    method: 'POST', body: JSON.stringify({ direction, ...(stepIndex === undefined ? {} : { step_index: stepIndex }) }),
  });
}

export function runCode(language: ApiLanguage, code: string, stdin = '') {
  return request<CodeRunResponse>('/code/run', { method: 'POST', body: JSON.stringify({ language, code, stdin }) });
}

export function submitProblem(problemId: string, language: ApiLanguage, code: string, sessionId?: string) {
  return request<SubmissionResponse>(`/problems/${encodeURIComponent(problemId)}/submissions`, {
    method: 'POST', body: JSON.stringify({ language, code, ...(sessionId ? { session_id: sessionId } : {}) }),
  });
}

type StreamCallbacks = {
  onDelta: (delta: string) => void;
  onComplete: (messages: { user_message: TutorMessage; tutor_message: TutorMessage }) => void;
  onError: (message: string) => void;
};

export async function streamMessage(sessionId: string, content: string, mode: LearningMode, callbacks: StreamCallbacks, signal?: AbortSignal) {
  const token = getToken();
  if (!token) throw new ApiError(401, 'UNAUTHORIZED', 'Your learner session expired. Reload to reconnect.');
  const response = await fetch(`${API_BASE}/sessions/${encodeURIComponent(sessionId)}/messages/stream`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream', Authorization: `Bearer ${token}` },
    body: JSON.stringify({ content, mode, request_id: crypto.randomUUID?.() ?? `${Date.now()}` }),
    signal,
  });
  if (!response.ok || !response.body) {
    const body = await response.json().catch(() => null) as { error?: { code?: string; message?: string } } | null;
    throw new ApiError(response.status, body?.error?.code ?? 'STREAM_INIT_ERROR', body?.error?.message ?? `Tutor stream failed (${response.status})`);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';
  let completed = false;
  const consumeFrame = (rawFrame: string) => {
    const frame = rawFrame.replace(/\r/g, '').trim();
    if (!frame) return;
    let event = 'message';
    let data = '';
    for (const line of frame.split('\n')) {
      if (line.startsWith('event:')) event = line.slice(6).trim();
      if (line.startsWith('data:')) data += `${data ? '\n' : ''}${line.slice(5).trim()}`;
    }
    if (!data) return;
    const payload = JSON.parse(data) as { delta?: string; tutor_message?: TutorMessage; user_message?: TutorMessage; message?: string };
    if (event === 'content_delta' && payload.delta) callbacks.onDelta(payload.delta);
    if (event === 'message_complete' && payload.tutor_message && payload.user_message) {
      completed = true;
      callbacks.onComplete({ user_message: payload.user_message, tutor_message: payload.tutor_message });
    }
    if (event === 'error') callbacks.onError(payload.message ?? 'The tutor could not complete this response.');
  };
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const frames = buffer.split(/\r?\n\r?\n/);
    buffer = frames.pop() ?? '';
    frames.forEach(consumeFrame);
  }
  buffer += decoder.decode();
  if (buffer.trim()) consumeFrame(buffer);
  if (!completed) callbacks.onError('The tutor stream ended before a complete response arrived.');
}
