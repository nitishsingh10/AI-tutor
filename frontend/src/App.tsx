import { useEffect, useRef, useState } from 'react';
import {
  AlertTriangle,
  BookOpen,
  Bot,
  Code2,
  GitBranch,
  HelpCircle,
  Lightbulb,
  PlusCircle,
  RefreshCw,
  Send,
  Sparkles,
  User,
} from 'lucide-react';
import {
  createSession,
  fetchHealth,
  fetchModules,
  resetSession,
  submitInteraction,
} from './api';
import { ProblemPanel } from './components/ProblemPanel';
import { SandboxPanel } from './components/SandboxPanel';
import { SummaryCard } from './components/SummaryCard';
import { Visualizer } from './components/Visualizer';
import type {
  CatalogModule,
  HealthResponse,
  InteractionResponse,
  TutorAction,
} from './types';

type ActiveTab = 'workspace' | 'concept' | 'custom';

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
  const [catalog, setCatalog] = useState<CatalogModule[]>([]);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [activeTab, setActiveTab] = useState<ActiveTab>('workspace');
  const [input, setInput] = useState('');
  const [customTopic, setCustomTopic] = useState('');
  const [customQuestion, setCustomQuestion] = useState('');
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
        const [s, h, m] = await Promise.all([
          createSession(),
          fetchHealth().catch(() => null),
          fetchModules().catch(() => ({ default_module: 'binary_search', modules: [] })),
        ]);
        if (!cancelled) {
          setSession(s);
          setHealth(h);
          setCatalog(m.modules);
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

  async function handleSelectModule(moduleId: string) {
    if (submitting) return;
    setSubmitting(true);
    setError(null);
    try {
      const fresh = await createSession({ module_id: moduleId });
      setSession(fresh);
      setInput('');
      setActiveTab('workspace');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load module.');
    } finally {
      setSubmitting(false);
    }
  }

  async function handleCreateCustom(e: React.FormEvent) {
    e.preventDefault();
    if (!customQuestion.trim() || submitting) return;
    setSubmitting(true);
    setError(null);
    try {
      const fresh = await createSession({
        custom_topic: customTopic.trim() || undefined,
        custom_question: customQuestion.trim(),
      });
      setSession(fresh);
      setInput('');
      setActiveTab('workspace');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not create custom DSA session.');
    } finally {
      setSubmitting(false);
    }
  }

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
      <div className="app-container">
        <div className="gh-box"><div className="gh-box-body">Loading Teach, Don’t Tell DSA Studio...</div></div>
      </div>
    );
  }

  if (!session) {
    return (
      <div className="app-container">
        <div className="error-box">{error ?? 'Unable to initialize learning session.'}</div>
      </div>
    );
  }

  const isCompleted = session.run_status === 'completed';

  return (
    <div>
      {/* GitHub-Style Header */}
      <header className="gh-header">
        <div className="gh-header-top">
          <div className="gh-repo-title">
            <GitBranch size={18} aria-hidden="true" />
            <span>
              teach-dont-tell / <strong>dsa-learning-companion</strong>
            </span>
            <span className="gh-label">Socratic Engine</span>
          </div>

          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, alignItems: 'center' }} aria-label="Run progress indicators">
            <span className="gh-label gh-label-blue" data-testid="turn-counter">
              Turns: {session.turns_used} / {session.max_turns}
            </span>
            <span className="gh-label gh-label-amber" data-testid="hint-counter">
              <Lightbulb size={12} aria-hidden="true" />
              Hints: {session.hints_used} / {session.max_hints}
            </span>
            <span className="gh-label gh-label-purple" data-testid="clarification-indicator">
              <HelpCircle size={12} aria-hidden="true" />
              Clarification: {session.clarification_used ? 'Used (1/1)' : 'Available (0/1)'}
            </span>
            <span className={`gh-label ${isCompleted ? 'gh-label-green' : ''}`} data-testid="run-status">
              {isCompleted ? 'Run Complete' : 'Run Active'}
            </span>
            {health && (
              <span className="gh-label" title={`Backend model: ${health.provider.model}`}>
                <Sparkles size={12} aria-hidden="true" />
                {session.is_fallback
                  ? 'Fallback Mode'
                  : `${health.provider.provider} (${health.provider.configured ? 'Live' : 'Unconfigured'})`}
              </span>
            )}
            <button type="button" className="btn" onClick={handleStartNewRun} disabled={submitting}>
              <RefreshCw size={13} /> Start New Run
            </button>
          </div>
        </div>

        <nav className="gh-nav-tabs" aria-label="Workspace sections">
          <button
            type="button"
            className={`gh-tab ${activeTab === 'workspace' ? 'active' : ''}`}
            onClick={() => setActiveTab('workspace')}
          >
            <Code2 size={15} aria-hidden="true" /> Learn & Visualize
          </button>
          <button
            type="button"
            className={`gh-tab ${activeTab === 'concept' ? 'active' : ''}`}
            onClick={() => setActiveTab('concept')}
          >
            <BookOpen size={15} aria-hidden="true" /> Concept Card & Rules
          </button>
          <button
            type="button"
            className={`gh-tab ${activeTab === 'custom' ? 'active' : ''}`}
            onClick={() => setActiveTab('custom')}
          >
            <PlusCircle size={15} aria-hidden="true" /> Ask Any DSA Question
          </button>
        </nav>
      </header>

      {/* Curated DSA Topic Selector Strip */}
      <div className="gh-topic-bar">
        <div className="gh-topic-inner" role="navigation" aria-label="DSA topic switcher">
          <span style={{ fontSize: 12, fontWeight: 600, color: 'var(--gh-fg-muted)', marginRight: 4 }}>
            DSA Modules:
          </span>
          {catalog.map((mod) => (
            <button
              key={mod.module_id}
              type="button"
              className={`topic-chip ${session.module_id === mod.module_id ? 'active' : ''}`}
              onClick={() => handleSelectModule(mod.module_id)}
              disabled={submitting}
            >
              {mod.category}: {mod.title.split('—')[0].trim()}
            </button>
          ))}
          <button
            type="button"
            className={`topic-chip ${session.module_id.startsWith('custom_') ? 'active' : ''}`}
            onClick={() => setActiveTab('custom')}
          >
            + Any Custom DSA
          </button>
        </div>
      </div>

      <main className="app-container">
        {session.is_fallback && session.fallback_notice && (
          <div className="fallback-banner" role="status">
            <AlertTriangle size={16} aria-hidden="true" />
            <span>{session.fallback_notice}</span>
          </div>
        )}

        {activeTab === 'custom' && (
          <section className="gh-box" style={{ marginBottom: 20 }} aria-label="Ask Any DSA Question">
            <div className="gh-box-header">
              <h2 className="gh-box-title">
                <PlusCircle size={16} aria-hidden="true" /> Start a Socratic Run on Any DSA Question
              </h2>
            </div>
            <form className="gh-box-body" onSubmit={handleCreateCustom}>
              <div style={{ marginBottom: 12 }}>
                <label htmlFor="custom-topic" style={{ display: 'block', fontWeight: 600, marginBottom: 4 }}>
                  Topic / Algorithm Name (optional)
                </label>
                <input
                  id="custom-topic"
                  type="text"
                  value={customTopic}
                  onChange={(e) => setCustomTopic(e.target.value)}
                  placeholder="e.g. Kadane's Algorithm, Dijkstra Shortest Path, QuickSort, Trie..."
                  style={{
                    width: '100%',
                    padding: '7px 10px',
                    borderRadius: 6,
                    border: '1px solid var(--gh-border-default)',
                  }}
                />
              </div>
              <div style={{ marginBottom: 12 }}>
                <label htmlFor="custom-question" style={{ display: 'block', fontWeight: 600, marginBottom: 4 }}>
                  DSA Question / Problem Statement
                </label>
                <textarea
                  id="custom-question"
                  value={customQuestion}
                  onChange={(e) => setCustomQuestion(e.target.value)}
                  placeholder="Paste any DSA problem or trace prompt..."
                  rows={3}
                  style={{
                    width: '100%',
                    padding: '8px 10px',
                    borderRadius: 6,
                    border: '1px solid var(--gh-border-default)',
                  }}
                  required
                />
              </div>
              <button type="submit" className="btn btn-primary" disabled={submitting || !customQuestion.trim()}>
                Launch Custom DSA Session
              </button>
            </form>
          </section>
        )}

        {activeTab === 'concept' && (
          <div style={{ maxWidth: 820, margin: '0 auto' }}>
            <ProblemPanel problem={session.problem} />
          </div>
        )}

        {activeTab === 'workspace' && (
          <div className="gh-grid">
            <ProblemPanel problem={session.problem} />

            <div className="stack-col">
              <Visualizer spec={session.visualization} />

              <section className="gh-box" aria-label="AI Tutor Conversation">
                <div className="gh-box-header">
                  <h2 className="gh-box-title">
                    <Bot size={16} aria-hidden="true" />
                    Socratic Tutor Timeline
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

                <div className="gh-box-body">
                  <div className="chat-feed" aria-live="polite">
                    <div className="gh-comment">
                      <div className="gh-comment-header">
                        <strong>AI Tutor</strong>
                        <span className="gh-label gh-label-blue">Prompt</span>
                      </div>
                      <div className="gh-comment-body">{session.problem.prompt}</div>
                    </div>

                    {session.history.map((turn) => (
                      <div key={turn.turn_number} style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                        <div className="gh-comment learner">
                          <div className="gh-comment-header">
                            <span style={{ display: 'inline-flex', alignItems: 'center', gap: 5 }}>
                              <User size={13} aria-hidden="true" /> <strong>You</strong> commented on Turn {turn.turn_number}
                            </span>
                          </div>
                          <div className="gh-comment-body">
                            {turn.learner_message || <em>(Empty submission)</em>}
                          </div>
                        </div>

                        <div className="gh-comment">
                          <div className="gh-comment-header">
                            <strong>AI Tutor</strong>
                            <span className="gh-label gh-label-purple">
                              {formatActionLabel(turn.action, turn.hint_number)}
                            </span>
                          </div>
                          <div className="gh-comment-body">{turn.tutor_message}</div>
                        </div>
                      </div>
                    ))}
                    <div ref={feedEndRef} />
                  </div>

                  {error && <div className="error-box" style={{ marginTop: 12 }}>{error}</div>}

                  {!isCompleted && (
                    <form className="composer" onSubmit={handleSubmit} style={{ marginTop: 14 }}>
                      <label htmlFor="learner-input" style={{ display: 'block', fontSize: 13, fontWeight: 600, marginBottom: 6 }}>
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
                        placeholder="Write your step-by-step explanation here..."
                        disabled={submitting}
                      />
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 8, flexWrap: 'wrap', gap: 8 }}>
                        <span style={{ fontSize: 12, color: 'var(--gh-fg-muted)' }}>
                          Press Ctrl/Cmd + Enter to submit. Every submission uses 1 turn.
                        </span>
                        <button type="submit" className="btn btn-primary" disabled={submitting}>
                          <Send size={14} /> {submitting ? 'Evaluating...' : 'Submit Response'}
                        </button>
                      </div>
                    </form>
                  )}
                </div>
              </section>

              {session.summary && (
                <SummaryCard
                  summary={session.summary}
                  workedSolution={session.worked_solution}
                  onStartNewRun={handleStartNewRun}
                  busy={submitting}
                />
              )}

              <SandboxPanel
                moduleId={session.module_id}
                starterCode={session.problem.starter_code}
              />
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

export default App;
