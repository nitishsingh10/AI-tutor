import { useEffect, useRef, useState } from 'react';
import {
  AlertTriangle,
  ArrowLeft,
  Bot,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Code2,
  Eye,
  Play,
  RefreshCw,
  RotateCcw,
  Send,
  UserRound,
  XCircle,
} from 'lucide-react';
import {
  createSession,
  evaluateBinarySearchSandbox,
  resetSession,
  submitInteraction,
  type BinarySearchSandboxEvaluation,
} from '../api';
import type { InteractionResponse, TurnRecord } from '../types';
import MarkdownContent from './MarkdownContent';
import { ProblemPanel } from './ProblemPanel';
import { SummaryCard } from './SummaryCard';
import { Visualizer } from './Visualizer';

interface ChallengeCompanionProps {
  onExploreTopics: () => void;
}

const DEFAULT_BS_CODE = `def binary_search(arr, target):
    low, high = 0, len(arr) - 1
    while low <= high:
        mid = (low + high) // 2
        if arr[mid] == target:
            return mid
        elif arr[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return -1
`;

function actionLabel(record: TurnRecord): string {
  if (record.action === 'ask_clarification') return 'Clarifying question';
  if (record.action === 'give_hint') return record.hint_number ? `Hint ${record.hint_number} of 2` : 'Progressive hint';
  if (record.action === 'redirect') return 'Redirect';
  if (record.action === 'reveal_solution') return 'Worked solution';
  return 'Understanding summary';
}

export function ChallengeCompanion({ onExploreTopics }: ChallengeCompanionProps) {
  const [session, setSession] = useState<InteractionResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [draft, setDraft] = useState('');
  const [extensionOpen, setExtensionOpen] = useState(false);
  const [bsCode, setBsCode] = useState(DEFAULT_BS_CODE);
  const [evalResult, setEvalResult] = useState<BinarySearchSandboxEvaluation | null>(null);
  const [evalBusy, setEvalBusy] = useState(false);
  const [evalError, setEvalError] = useState('');
  const feedRef = useRef<HTMLDivElement | null>(null);

  async function initChallenge() {
    setLoading(true);
    setError('');
    try {
      const created = await createSession({ module_id: 'binary_search' });
      setSession(created);
      setDraft('');
      setEvalResult(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to start Binary Search session.');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void initChallenge();
  }, []);

  useEffect(() => {
    if (feedRef.current) {
      feedRef.current.scrollTop = feedRef.current.scrollHeight;
    }
  }, [session?.history.length, session?.summary]);

  async function handleInteract(action: 'submit' | 'show_solution') {
    if (!session || busy || session.run_status === 'completed') return;
    setBusy(true);
    setError('');
    try {
      const updated = await submitInteraction(
        session.session_id,
        action === 'show_solution' ? '' : draft,
        action,
      );
      setSession(updated);
      if (action === 'submit') setDraft('');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to submit response.');
    } finally {
      setBusy(false);
    }
  }

  async function handleResetRun() {
    if (!session || busy) return;
    setBusy(true);
    setError('');
    try {
      const fresh = await resetSession(session.session_id);
      setSession(fresh);
      setDraft('');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to reset run.');
    } finally {
      setBusy(false);
    }
  }

  async function handleEvaluateBinarySearch() {
    if (!session || evalBusy || !bsCode.trim()) return;
    setEvalBusy(true);
    setEvalError('');
    try {
      const result = await evaluateBinarySearchSandbox(session.session_id, bsCode);
      setEvalResult(result);
    } catch (err) {
      setEvalError(err instanceof Error ? err.message : 'Code evaluation request failed.');
    } finally {
      setEvalBusy(false);
    }
  }

  if (loading) {
    return (
      <section className="workspace-empty" aria-live="polite">
        <p>Preparing Binary Search Challenge…</p>
      </section>
    );
  }

  if (!session) {
    return (
      <section className="workspace-empty">
        <span className="eyebrow">Binary Search Companion</span>
        <h1>Unable to load challenge session</h1>
        <p>{error || 'The tutoring service did not respond.'}</p>
        <button className="button button-primary" type="button" onClick={() => void initChallenge()}>
          <RotateCcw size={14} aria-hidden="true" /> Retry challenge
        </button>
      </section>
    );
  }

  const completed = session.run_status === 'completed';

  return (
    <section className="workspace-page product-workspace">
      <div className="workspace-title-row product-workspace-title">
        <div>
          <button type="button" className="back-link" onClick={onExploreTopics}>
            <ArrowLeft size={14} aria-hidden="true" /> Explore all DSA topics
          </button>
          <span className="eyebrow">
            <span className="status-dot" aria-hidden="true" /> Teach, Don’t Tell · Concept Card Evaluation
          </span>
          <h1>Binary Search Companion</h1>
          <p>
            Explain how Binary Search finds target <strong>31</strong> in{' '}
            <code>[3, 8, 12, 17, 23, 31, 38, 42, 56]</code> in up to 3 turns with progressive guidance.
          </p>
        </div>

        <div className="challenge-header-actions">
          <div className="run-meters" aria-label="Run limits and progress">
            <span>
              Turns <strong>{session.turns_used}/{session.max_turns}</strong>
            </span>
            <span>
              Hints <strong>{session.hints_used}/{session.max_hints}</strong>
            </span>
            <span>
              Clarify <strong>{session.clarification_used ? 1 : 0}/{session.max_clarifications}</strong>
            </span>
            <span className={`run-status ${completed ? 'is-complete' : ''}`}>
              {completed ? 'Complete' : 'Active'}
            </span>
          </div>
          <button
            type="button"
            className="button button-outline button-small"
            onClick={() => void handleResetRun()}
            disabled={busy}
          >
            <RefreshCw size={14} aria-hidden="true" /> Start New Run
          </button>
        </div>
      </div>

      {error && (
        <div className="error-banner" role="alert">
          <span>{error}</span>
          <button className="icon-button" type="button" aria-label="Dismiss message" onClick={() => setError('')}>
            ×
          </button>
        </div>
      )}

      {session.is_fallback && session.fallback_notice && (
        <div className="fallback-banner" role="status">
          <AlertTriangle size={15} aria-hidden="true" />
          <span>{session.fallback_notice}</span>
        </div>
      )}

      <div className="workspace-grid product-workspace-grid">
        <div className="workspace-primary product-workspace-primary">
          <Visualizer spec={session.visualization} />

          <section className="panel tutor-panel" aria-labelledby="challenge-tutor-heading">
            <div className="panel-header tutor-heading">
              <div className="tutor-heading-main">
                <div className="panel-icon">
                  <Bot size={17} aria-hidden="true" />
                </div>
                <div>
                  <h2 id="challenge-tutor-heading">Socratic companion</h2>
                  <span>
                    {completed
                      ? 'Run finished · Review your summary or click Start New Run'
                      : `Turn ${session.turns_used + 1} of ${session.max_turns} · ${session.hints_remaining} hint${session.hints_remaining === 1 ? '' : 's'} remaining`}
                  </span>
                </div>
              </div>
              <div className="tutor-quick-actions">
                <button
                  type="button"
                  className="button button-outline button-small"
                  onClick={() => void handleInteract('show_solution')}
                  disabled={busy || completed}
                >
                  <Eye size={14} aria-hidden="true" /> Show Solution
                </button>
              </div>
            </div>

            <div className="panel-body tutor-body">
              <div
                ref={feedRef}
                className="chat-feed"
                role="region"
                aria-label="Challenge conversation transcript"
                aria-live="polite"
                tabIndex={0}
              >
                <article className="message tutor-message">
                  <div className="message-meta">
                    <span className="avatar tutor-avatar" aria-hidden="true">
                      <Bot size={14} />
                    </span>
                    <strong>Learning Companion</strong>
                    <span className="message-tag">Concept Card Prompt</span>
                  </div>
                  <MarkdownContent content={session.problem.prompt} />
                </article>

                {session.history.map((turn) => (
                  <div className="message-pair" key={turn.turn_number}>
                    <article className="message learner-message">
                      <div className="message-meta">
                        <span className="avatar learner-avatar" aria-hidden="true">
                          <UserRound size={14} />
                        </span>
                        <strong>You</strong>
                        <span className="message-tag">Turn {turn.turn_number} of {session.max_turns}</span>
                      </div>
                      <p>{turn.learner_message.trim() ? turn.learner_message : '[Empty submission]'}</p>
                    </article>

                    <article className="message tutor-message">
                      <div className="message-meta">
                        <span className="avatar tutor-avatar" aria-hidden="true">
                          <Bot size={14} />
                        </span>
                        <strong>Learning Companion</strong>
                        <span className="message-tag">{actionLabel(turn)}</span>
                        {turn.is_fallback && <span className="status-pill muted">Fallback active</span>}
                      </div>
                      <MarkdownContent content={turn.tutor_message} />
                    </article>
                  </div>
                ))}
              </div>

              {session.summary && (
                <div className="challenge-summary-wrap">
                  <SummaryCard
                    summary={session.summary}
                    workedSolution={session.worked_solution}
                    onStartNewRun={() => void handleResetRun()}
                    busy={busy}
                  />
                </div>
              )}

              <form
                className="composer"
                onSubmit={(event) => {
                  event.preventDefault();
                  void handleInteract('submit');
                }}
              >
                <label htmlFor="challenge-explanation">
                  Your explanation
                  <span>
                    {completed
                      ? 'Run complete'
                      : `${session.turns_remaining} turn${session.turns_remaining === 1 ? '' : 's'} left · Enter submits`}
                  </span>
                </label>
                <textarea
                  id="challenge-explanation"
                  value={draft}
                  onChange={(event) => setDraft(event.target.value)}
                  onKeyDown={(event) => {
                    if (event.key === 'Enter' && (!event.shiftKey || event.metaKey || event.ctrlKey)) {
                      event.preventDefault();
                      if (!busy && !completed) {
                        void handleInteract('submit');
                      }
                    }
                  }}
                  rows={4}
                  placeholder="Write low/high setup, mid calculations, boundary updates, final index, and elements inspected…"
                  disabled={busy || completed}
                />
                <div className="composer-footer">
                  <span>Empty, partial, or off-topic turns are handled transparently within the 3-turn rule.</span>
                  <div className="challenge-composer-buttons">
                    <button
                      type="button"
                      className="button button-quiet"
                      onClick={() => void handleInteract('show_solution')}
                      disabled={busy || completed}
                    >
                      <Eye size={14} aria-hidden="true" /> Show Solution
                    </button>
                    <button className="button button-primary" type="submit" disabled={busy || completed}>
                      <Send size={14} aria-hidden="true" /> {busy ? 'Evaluating…' : 'Submit answer'}
                    </button>
                  </div>
                </div>
              </form>
            </div>
          </section>

          <section className="panel sandbox-panel">
            <button
              className="practice-toggle code-section-toggle"
              type="button"
              onClick={() => setExtensionOpen((prev) => !prev)}
              aria-expanded={extensionOpen}
              aria-controls="challenge-coding-extension"
            >
              <div>
                <div className="panel-icon">
                  <Code2 size={17} aria-hidden="true" />
                </div>
                <div>
                  <span className="panel-kicker">OPTIONAL STRETCH EXTENSION</span>
                  <h2>Test Binary Search Python Implementation</h2>
                  <p>Run your `binary_search(arr, target)` function against the 6 official Concept Card test cases</p>
                </div>
              </div>
              {extensionOpen ? (
                <ChevronDown className="chevron-up" size={18} aria-hidden="true" />
              ) : (
                <ChevronRight size={18} aria-hidden="true" />
              )}
            </button>

            {extensionOpen && (
              <div id="challenge-coding-extension" className="sandbox-editor-wrap">
                <div className="code-editor">
                  <div className="code-editor-top">
                    <span className="code-window-dots" aria-hidden="true">
                      <i />
                      <i />
                      <i />
                    </span>
                    <span className="editor-file">binary_search.py · 6 official test cases</span>
                  </div>
                  <label className="sr-only" htmlFor="challenge-python-editor">
                    Python binary_search function implementation
                  </label>
                  <textarea
                    id="challenge-python-editor"
                    spellCheck={false}
                    value={bsCode}
                    onChange={(event) => setBsCode(event.target.value)}
                  />
                  <div className="code-editor-footer">
                    <span>Isolated subprocess validation</span>
                    <button
                      type="button"
                      className="button button-primary button-small"
                      disabled={evalBusy || !bsCode.trim()}
                      onClick={() => void handleEvaluateBinarySearch()}
                    >
                      <Play size={12} aria-hidden="true" /> {evalBusy ? 'Testing…' : 'Run 6 test cases'}
                    </button>
                  </div>
                </div>

                {evalError && (
                  <div className="error-box" role="alert">
                    {evalError}
                  </div>
                )}

                {evalResult && (
                  <div className={`submission-result ${evalResult.accepted ? 'accepted' : 'failed'}`}>
                    <div>
                      <strong>
                        {evalResult.accepted ? 'All 6 test cases passed' : 'Some test cases need attention'}
                      </strong>
                      <span>
                        {evalResult.passed_count} / {evalResult.total_count} passed
                      </span>
                    </div>
                    {evalResult.error && <p>{evalResult.error}</p>}
                    {evalResult.results.map((item, idx) => (
                      <div className="test-case-row" key={idx}>
                        {item.passed ? (
                          <CheckCircle2 size={14} aria-hidden="true" />
                        ) : (
                          <XCircle size={14} aria-hidden="true" />
                        )}
                        <span>
                          arr={JSON.stringify(item.array)}, target={item.target} → expected {item.expected}, got{' '}
                          {item.actual === null ? 'none' : item.actual}
                        </span>
                        <strong>{item.passed ? 'Passed' : item.error || 'Failed'}</strong>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </section>
        </div>

        <aside className="workspace-aside product-workspace-aside" aria-label="Binary Search Concept Card">
          <ProblemPanel problem={session.problem} />
        </aside>
      </div>
    </section>
  );
}
