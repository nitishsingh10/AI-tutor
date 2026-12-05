import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import TutorPanel from './TutorPanel';
import type { LearningSession } from '../types-v1';

const BASE_SESSION: LearningSession = {
  session_id: 'sess_1',
  user_id: 'usr_1',
  topic_id: 'dijkstras_algorithm',
  topic_title: "Dijkstra's Algorithm",
  custom_topic: null,
  custom_question: null,
  language: 'python',
  learner_level: 'intermediate',
  current_lesson_id: null,
  learning_mode: 'teaching',
  status: 'active',
  turns_used: 0,
  hints_used: 0,
  message_count: 0,
  lessons_started: [],
  lessons_completed: [],
  active_simulation_id: null,
  simulator_state: null,
  misconceptions_observed: [],
  progress_snapshot: {},
  summary: null,
  created_at: '2026-12-05T10:00:00Z',
  updated_at: '2026-12-05T10:00:00Z',
  completed_at: null,
};

describe('TutorPanel', () => {
  it('toggles full screen via button and exits cleanly on Escape', () => {
    render(
      <TutorPanel
        session={BASE_SESSION}
        topic={null}
        messages={[]}
        streamingText=""
        chatInput=""
        setChatInput={vi.fn()}
        selectedMode="teaching"
        setSelectedMode={vi.fn()}
        busy={false}
        onSubmit={vi.fn((e) => e.preventDefault())}
      />,
    );

    const section = screen.getByRole('region', { name: 'AI Tutor' });
    const toggle = screen.getByRole('button', { name: /open ai tutor in full screen/i });
    expect(section).not.toHaveClass('is-fullscreen');
    expect(toggle).toHaveAttribute('aria-pressed', 'false');

    fireEvent.click(toggle);
    expect(section).toHaveClass('is-fullscreen');
    expect(document.body.style.overflow).toBe('hidden');
    expect(screen.getByRole('button', { name: /exit full screen ai tutor/i })).toHaveAttribute('aria-pressed', 'true');

    fireEvent.keyDown(window, { key: 'Escape' });
    expect(section).not.toHaveClass('is-fullscreen');
    expect(document.body.style.overflow).toBe('');
  });

  it('allows switching tutoring modes cleanly', () => {
    const setSelectedMode = vi.fn();
    render(
      <TutorPanel
        session={BASE_SESSION}
        topic={null}
        messages={[]}
        streamingText=""
        chatInput="Why min-heap?"
        setChatInput={vi.fn()}
        selectedMode="teaching"
        setSelectedMode={setSelectedMode}
        busy={false}
        onSubmit={vi.fn((e) => e.preventDefault())}
      />,
    );

    fireEvent.change(screen.getByLabelText('Tutoring mode'), { target: { value: 'debugging' } });
    expect(setSelectedMode).toHaveBeenCalledWith('debugging');
  });

  it('tracks the 3-turn counter and locks input with Start new run after Turn 3', () => {
    const onResetRun = vi.fn();
    const { rerender } = render(
      <TutorPanel
        session={{ ...BASE_SESSION, turns_used: 2, max_turns: 3, status: 'active' }}
        topic={null}
        messages={[]}
        streamingText=""
        chatInput="Why pick the smallest unvisited vertex?"
        setChatInput={vi.fn()}
        selectedMode="teaching"
        setSelectedMode={vi.fn()}
        busy={false}
        onSubmit={vi.fn((e) => e.preventDefault())}
        onResetRun={onResetRun}
      />,
    );

    expect(screen.getByLabelText('Tutor turns used: 2 of 3')).toHaveTextContent('Turns 2/3');
    expect(screen.getByLabelText(/Your question/i)).not.toBeDisabled();
    expect(screen.queryByRole('button', { name: /start new run/i })).not.toBeInTheDocument();

    rerender(
      <TutorPanel
        session={{
          ...BASE_SESSION,
          turns_used: 3,
          max_turns: 3,
          status: 'completed',
          summary: { next_step: 'Practise invariants on the simulation trace.' },
        }}
        topic={null}
        messages={[]}
        streamingText=""
        chatInput=""
        setChatInput={vi.fn()}
        selectedMode="teaching"
        setSelectedMode={vi.fn()}
        busy={false}
        onSubmit={vi.fn((e) => e.preventDefault())}
        onResetRun={onResetRun}
      />,
    );

    expect(screen.getByLabelText('Tutor turns used: 3 of 3')).toHaveTextContent('Complete · 3/3');
    expect(screen.getByText('3-turn tutor run complete')).toBeInTheDocument();
    expect(screen.getByText('Practise invariants on the simulation trace.')).toBeInTheDocument();
    expect(screen.getByLabelText('Tutoring mode')).toBeDisabled();
    expect(screen.getByLabelText(/Your question/i)).toBeDisabled();
    expect(screen.getByRole('button', { name: /send to tutor/i })).toBeDisabled();

    fireEvent.click(screen.getByRole('button', { name: /start new run/i }));
    expect(onResetRun).toHaveBeenCalledTimes(1);
  });
});
