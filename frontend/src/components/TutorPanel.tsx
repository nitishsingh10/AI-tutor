import { useEffect, useRef, useState } from 'react';
import { Bot, Maximize2, Minimize2, Send, UserRound } from 'lucide-react';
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
                ? `${titleLabel} · Press Esc to exit full screen`
                : 'Ask the tutor about this step'}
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
              disabled={busy || session.status === 'completed'}
            >
              {LEARNING_MODES.map((m) => (
                <option key={m.value} value={m.value}>
                  {m.label}
                </option>
              ))}
            </select>
          </label>
          <span className="status-pill live">
            <span className="status-dot" /> Tutor ready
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
                if (!busy && chatInput.trim() && session.status !== 'completed') {
                  event.currentTarget.form?.requestSubmit();
                }
              }
            }}
            rows={fullscreen ? 4 : 3}
            placeholder="Why does this comparison eliminate half the range?"
            disabled={busy || session.status === 'completed'}
          />
          <div className="composer-footer">
            <span>Grounded in your current session</span>
            <button
              className="button button-primary"
              type="submit"
              disabled={busy || !chatInput.trim() || session.status === 'completed'}
            >
              <Send size={14} /> {busy ? 'Thinking…' : 'Send to tutor'}
            </button>
          </div>
        </form>
      </div>
    </section>
  );
}
