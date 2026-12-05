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
});
