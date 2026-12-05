import { useEffect, useRef, useState } from 'react';
import { Bot, Maximize2, Minimize2, RotateCcw, Send, UserRound } from 'lucide-react';
import MarkdownContent from './MarkdownContent';
import type { LearningMode, LearningSession, TopicDetail, TutorMessage } from '../types-v1';

const LEARNING_MODES: Array<{ value: LearningMode; label: string }> = [
  { value: 'teaching', label: 'Teaching' },
  { value: 'guided', label: 'Guided' },
  { value: 'practice', label: 'Practice' },
  { value: 'debugging', label: 'Debugging' },
  { value: 'revision', label: 'Revision' },
  { value: 'deep_dive', label: 'Deep dive' },
];

function pretty(value: string) {
  return value.replaceAll('_', ' ').replace(/\b\w/g, (letter) => letter.toUpperCase());
}

interface TutorPanelProps {
  session: LearningSession;
  topic: TopicDetail | null;
  messages: TutorMessage[];
  streamingText: string;
  chatInput: string;
  setChatInput: (value: string) => void;
  selectedMode: LearningMode;
  setSelectedMode: (mode: LearningMode) => void;
  busy: boolean;
  onSubmit: (event: React.FormEvent<HTMLFormElement>) => void;
  onResetRun?: () => void;
}

export default function TutorPanel({
  session,
  topic,
  messages,
  streamingText,
  chatInput,
  setChatInput,
  selectedMode,
  setSelectedMode,
  busy,
  onSubmit,
  onResetRun,
}: TutorPanelProps) {
  const [fullscreen, setFullscreen] = useState(false);
  const feedRef = useRef<HTMLDivElement | null>(null);
  const inputRef = useRef<HTMLTextAreaElement | null>(null);

  useEffect(() => {
    if (!fullscreen) return undefined;
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';

    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setFullscreen(false);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    window.requestAnimationFrame(() => inputRef.current?.focus());

    return () => {
      document.body.style.overflow = prevOverflow;
      window.removeEventListener('keydown', onKeyDown);
    };
  }, [fullscreen]);

  useEffect(() => {
    if (feedRef.current) {
      feedRef.current.scrollTop = feedRef.current.scrollHeight;
    }
  }, [messages.length, streamingText, fullscreen]);

  const titleLabel = topic?.title ?? session.custom_topic ?? session.topic_title;
  const maxTurns = session.max_turns ?? 3;
  const turnsUsed = Math.min(session.turns_used, maxTurns);
  const turnsRemaining = Math.max(0, maxTurns - turnsUsed);
  const turnLimitReached = session.status === 'completed' || turnsUsed >= maxTurns;
  const nextStepSummary =
    typeof session.summary?.next_step === 'string' && session.summary.next_step.trim()
      ? session.summary.next_step.trim()
      : null;

  return (
    <section
      className={`tutor-panel panel ${fullscreen ? 'is-fullscreen' : ''}`}
      aria-label="AI Tutor"
    >
      <div className="panel-header tutor-heading">
        <div className="tutor-heading-main">
          <div className="panel-icon">
            <Bot size={17} />
          </div>
          <div>
            <h2>Think it through</h2>
            <span>
              {fullscreen
                ? `${titleLabel} · ${turnsUsed}/${maxTurns} turns · Press Esc to exit full screen`
                : turnLimitReached
                  ? `${maxTurns}-turn run complete · Start a new run to keep practising`
                  : `${turnsRemaining} turn${turnsRemaining === 1 ? '' : 's'} left · Stays focused on ${titleLabel}`}
            </span>
          </div>
        </div>

        <div className="tutor-heading-actions">
          <label className="tutor-mode-select">
            <span className="sr-only">Tutoring mode</span>
            <select
              aria-label="Tutoring mode"
              value={selectedMode}
              onChange={(event) => setSelectedMode(event.target.value as LearningMode)}
              disabled={busy || turnLimitReached}
            >
              {LEARNING_MODES.map((m) => (
                <option key={m.value} value={m.value}>
                  {m.label}
                </option>
              ))}
            </select>
          </label>
          <span
            className={`status-pill ${turnLimitReached ? 'done' : 'live'}`}
            aria-label={`Tutor turns used: ${turnsUsed} of ${maxTurns}`}
          >
            <span className="status-dot" />{' '}
            {turnLimitReached ? `Complete · ${turnsUsed}/${maxTurns}` : `Turns ${turnsUsed}/${maxTurns}`}
          </span>
          <button
            type="button"
            className="button button-quiet button-small tutor-fullscreen-btn"
            aria-pressed={fullscreen}
            aria-label={fullscreen ? 'Exit full screen AI tutor' : 'Open AI tutor in full screen'}
            onClick={() => setFullscreen((prev) => !prev)}
          >
            {fullscreen ? <Minimize2 size={14} /> : <Maximize2 size={14} />}
            <span>{fullscreen ? 'Exit full screen' : 'Full screen'}</span>
          </button>
        </div>
      </div>

      <div className="panel-body tutor-body">
        <div ref={feedRef} className="chat-feed" aria-live="polite">
          {session.custom_question && messages.length === 0 && (
            <article className="message learner-message">
              <div className="message-meta">
                <span className="avatar learner-avatar">
                  <UserRound size={14} />
                </span>
                <strong>You</strong>
                <span className="message-tag">Starting question</span>
              </div>
              <MarkdownContent content={session.custom_question} />
            </article>
          )}

          {!messages.length && !streamingText && !session.custom_question && (
            <article className="message tutor-message">
              <div className="message-meta">
                <span className="avatar tutor-avatar">
                  <Bot size={14} />
                </span>
                <strong>TraceLab tutor</strong>
                <span className="message-tag">Ready</span>
              </div>
              <MarkdownContent
                content={
                  topic?.capabilities.tutor
                    ? 'Tell me how you are thinking about the current idea, or ask for a hint. I’ll use this lesson and trace as context.'
                    : 'Ask a question about the concept and I’ll help you reason through it.'
                }
              />
            </article>
          )}

          {messages.map((item) => (
            <article
              className={`message ${item.role === 'learner' ? 'learner-message' : 'tutor-message'}`}
              key={item.message_id}
            >
              <div className="message-meta">
                <span className={`avatar ${item.role === 'learner' ? 'learner-avatar' : 'tutor-avatar'}`}>
                  {item.role === 'learner' ? <UserRound size={14} /> : <Bot size={14} />}
                </span>
                <strong>{item.role === 'learner' ? 'You' : 'TraceLab tutor'}</strong>
                <span className="message-tag">
                  {item.role === 'learner' ? pretty(item.mode) : pretty(item.pedagogical_intent)}
                </span>
                {item.is_fallback && <span className="status-pill">Fallback</span>}
              </div>
              <MarkdownContent content={item.content} />
              {item.fallback_notice && <small className="fallback-inline">{item.fallback_notice}</small>}
            </article>
          ))}

          {streamingText && (
            <article className="message tutor-message">
              <div className="message-meta">
                <span className="avatar tutor-avatar">
                  <Bot size={14} />
                </span>
                <strong>TraceLab tutor</strong>
                <span className="message-tag">Responding…</span>
              </div>
              <MarkdownContent content={streamingText} />
              <span className="stream-cursor">▍</span>
            </article>
          )}
        </div>

        {turnLimitReached && (
          <div className="tutor-run-banner" role="status">
            <div className="tutor-run-banner-copy">
              <strong>{maxTurns}-turn tutor run complete</strong>
              <span>
                {nextStepSummary ??
                  `Review your takeaways on ${titleLabel}, or start a fresh ${maxTurns}-turn run.`}
              </span>
            </div>
            {onResetRun && (
              <button
                type="button"
                className="button button-primary button-small"
                onClick={onResetRun}
                disabled={busy}
              >
                <RotateCcw size={14} /> Start new run
              </button>
            )}
          </div>
        )}

        <form className="composer" onSubmit={onSubmit}>
          <label htmlFor="tutor-message">
            Your question <span>Enter to send · Shift+Enter for newline</span>
          </label>
          <textarea
            ref={inputRef}
            id="tutor-message"
            value={chatInput}
            onChange={(event) => setChatInput(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter' && (!event.shiftKey || event.metaKey || event.ctrlKey)) {
                event.preventDefault();
                if (!busy && chatInput.trim() && !turnLimitReached) {
                  event.currentTarget.form?.requestSubmit();
                }
              }
            }}
            rows={fullscreen ? 4 : 3}
            placeholder={
              turnLimitReached
                ? `This ${maxTurns}-turn run is complete. Start a new run to ask more questions.`
                : `Ask strictly about ${titleLabel} (unrelated topics are redirected).`
            }
            disabled={busy || turnLimitReached}
          />
          <div className="composer-footer">
            <span>
              {turnLimitReached
                ? `${turnsUsed} / ${maxTurns} turns used in this run`
                : `Topic-locked to ${titleLabel} · ${turnsRemaining} turn${turnsRemaining === 1 ? '' : 's'} remaining`}
            </span>
            <button
              className="button button-primary"
              type="submit"
              disabled={busy || !chatInput.trim() || turnLimitReached}
            >
              <Send size={14} /> {busy ? 'Thinking…' : 'Send to tutor'}
            </button>
          </div>
        </form>
      </div>
    </section>
  );
}
