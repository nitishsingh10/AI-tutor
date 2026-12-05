import { useEffect, useRef, useState } from 'react';
import {
  AlertTriangle,
  Bot,
  HelpCircle,
  Lightbulb,
  RefreshCw,
  Send,
  Sparkles,
  User,
} from 'lucide-react';
import { createSession, fetchHealth, resetSession, submitInteraction } from './api';
import { ProblemPanel } from './components/ProblemPanel';
import { SandboxPanel } from './components/SandboxPanel';
import { SummaryCard } from './components/SummaryCard';
import { Visualizer } from './components/Visualizer';
import type { HealthResponse, InteractionResponse, TutorAction } from './types';

function formatActionLabel(action: TutorAction, hintNumber: number | null): string {
  switch (action) {
    case 'ask_clarification':
      return 'Neutral Clarification';
    case 'give_hint':
      return hintNumber ? `Hint ${hintNumber}` : 'Hint';
    case 'redirect':
      return 'Redirect';
    case 'reveal_solution':
      return 'Solution Revealed';
    case 'complete_summary':
      return 'Complete';
  }
}

export function App() {
  const [session, setSession] = useState<InteractionResponse | null>(null);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const feedEndRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function init() {
      setLoading(true);
      setError(null);
      try {
        const [s, h] = await Promise.all([createSession(), fetchHealth().catch(() => null)]);
        if (!cancelled) {
          setSession(s);
          setHealth(h);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : 'Could not start learning session.');
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    init();
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (feedEndRef.current && typeof feedEndRef.current.scrollIntoView === 'function') {
      feedEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [session?.history.length]);

  async function handleSubmit(e?: React.FormEvent) {
    e?.preventDefault();
    if (!session || submitting || session.run_status === 'completed') return;
    setSubmitting(true);
    setError(null);
    try {
      const updated = await submitInteraction(session.session_id, input, 'submit');
      setSession(updated);
      setInput('');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Submission failed.');
    } finally {
      setSubmitting(false);
    }
  }

  async function handleShowSolution() {
    if (!session || submitting || session.run_status === 'completed') return;
    setSubmitting(true);
    setError(null);
    try {
      const updated = await submitInteraction(session.session_id, '', 'show_solution');
      setSession(updated);
      setInput('');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to reveal solution.');
    } finally {
      setSubmitting(false);
    }
  }

  async function handleStartNewRun() {
    if (!session || submitting) return;
    setSubmitting(true);
    setError(null);
    try {
      const fresh = await resetSession(session.session_id);
      setSession(fresh);
      setInput('');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to reset run.');
    } finally {
      setSubmitting(false);
    }
  }

  if (loading) {
    return (
      <main className="app-shell">
        <div className="card">Loading AI Programming Learning Companion...</div>
      </main>
    );
  }

  if (!session) {
    return (
      <main className="app-shell">
        <div className="card">
          <div className="error-box">{error ?? 'Unable to initialize learning session.'}</div>
        </div>
      </main>
    );
  }

  const isCompleted = session.run_status === 'completed';

  return (
    <div className="app-shell">
      <header className="top-header">
        <div className="brand-block">
          <h1>Teach, Don’t Tell — AI Learning Companion</h1>
          <p className="brand-subtitle">
            Socratic programming tutor grounded in the Binary Search Concept Card
          </p>
        </div>

        <div className="status-pills" aria-label="Run progress indicators">
          <span className="pill pill-primary" data-testid="turn-counter">
            Turns: {session.turns_used} / {session.max_turns}
          </span>
          <span className="pill pill-amber" data-testid="hint-counter">
            <Lightbulb size={14} aria-hidden="true" />
            Hints: {session.hints_used} / {session.max_hints}
          </span>
          <span className="pill pill-indigo" data-testid="clarification-indicator">
            <HelpCircle size={14} aria-hidden="true" />
            Clarification: {session.clarification_used ? 'Used (1/1)' : 'Available (0/1)'}
          </span>
          <span className={`pill ${isCompleted ? 'pill-emerald' : ''}`} data-testid="run-status">
            {isCompleted ? 'Run Complete' : 'Run Active'}
          </span>
          {health && (
            <span className="pill" title={`Active backend model: ${health.provider.model}`}>
              <Sparkles size={14} aria-hidden="true" />
              {session.is_fallback
                ? 'Fallback Mode'
                : `${health.provider.provider} (${health.provider.configured ? 'Live' : 'Unconfigured'})`}
            </span>
          )}
          <button
            type="button"
            className="btn btn-secondary"
            onClick={handleStartNewRun}
            disabled={submitting}
          >
            <RefreshCw size={14} /> Start New Run
          </button>
        </div>
      </header>

      {session.is_fallback && session.fallback_notice && (
        <div className="fallback-banner" role="status">
          <AlertTriangle size={18} aria-hidden="true" />
          <span>{session.fallback_notice}</span>
        </div>
      )}

      <main className="main-grid">
        <ProblemPanel problem={session.problem} />

        <div className="section-stack">
          <Visualizer spec={session.visualization} />

          <section className="card" aria-label="AI Tutor Conversation">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12, gap: 10 }}>
              <h2 className="card-title" style={{ margin: 0 }}>
                <Bot size={18} aria-hidden="true" />
                Tutor Conversation
              </h2>
              {!isCompleted && (
                <button
                  type="button"
                  className="btn btn-amber"
                  onClick={handleShowSolution}
                  disabled={submitting}
                >
                  Show Solution
                </button>
              )}
            </div>

            <div className="chat-feed" aria-live="polite">
              <div className="msg msg-tutor">
                <div className="msg-meta">
                  <span>AI Tutor</span>
                  <span className="action-badge">Welcome</span>
                </div>
                <div>
                  Explain step by step how Binary Search locates <strong>31</strong> in{' '}
                  <code className="mono">[3, 8, 12, 17, 23, 31, 38, 42, 56]</code>. Include initial
                  bounds, every <code>mid</code> check, boundary updates, final index, and number of
                  middle elements inspected.
                </div>
              </div>

              {session.history.map((turn) => (
                <div key={turn.turn_number} style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                  <div className="msg msg-learner">
                    <div className="msg-meta">
                      <span style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                        <User size={13} aria-hidden="true" /> You — Turn {turn.turn_number}
                      </span>
                    </div>
                    <div>{turn.learner_message || <em>(Empty submission)</em>}</div>
                  </div>

                  <div className="msg msg-tutor">
                    <div className="msg-meta">
                      <span>AI Tutor</span>
                      <span className="action-badge">
                        {formatActionLabel(turn.action, turn.hint_number)}
                      </span>
                    </div>
                    <div style={{ whiteSpace: 'pre-wrap' }}>{turn.tutor_message}</div>
                  </div>
                </div>
              ))}
              <div ref={feedEndRef} />
            </div>

            {error && <div className="error-box" style={{ marginTop: 12 }}>{error}</div>}

            {!isCompleted && (
              <form className="composer" onSubmit={handleSubmit}>
                <label htmlFor="learner-input" style={{ fontSize: '0.85rem', fontWeight: 600 }}>
                  Your Explanation ({session.turns_remaining} turn{session.turns_remaining === 1 ? '' : 's'} remaining)
                </label>
                <textarea
                  id="learner-input"
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={(e) => {
                    if ((e.metaKey || e.ctrlKey) && e.key === 'Enter') {
                      e.preventDefault();
                      void handleSubmit();
                    }
                  }}
                  placeholder="Write your Binary Search trace here (e.g. initial low/high, each mid index and value, how low/high change, final index, and count inspected)..."
                  disabled={submitting}
                />
                <div className="composer-actions">
                  <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                    Tip: Press Ctrl/Cmd + Enter to submit. Every submission uses 1 turn.
                  </span>
                  <button
                    type="submit"
                    className="btn btn-primary"
                    disabled={submitting}
                  >
                    <Send size={15} /> {submitting ? 'Evaluating...' : 'Submit Response'}
                  </button>
                </div>
              </form>
            )}
          </section>

          {session.summary && (
            <SummaryCard
              summary={session.summary}
              workedSolution={session.worked_solution}
              onStartNewRun={handleStartNewRun}
              busy={submitting}
            />
          )}

          <SandboxPanel sessionId={session.session_id} />
        </div>
      </main>
    </div>
  );
}

export default App;
