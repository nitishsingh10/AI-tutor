import { fireEvent, render, screen } from '@testing-library/react';
import axe from 'axe-core';
import { describe, expect, it, vi } from 'vitest';
import type { SimulationTrace } from '../types-v1';
import { ChallengeCompanion } from './ChallengeCompanion';
import MarkdownContent from './MarkdownContent';
import SimulationStage from './SimulationStage';
import TutorPanel from './TutorPanel';
import * as challengeApi from '../api';
import * as v1Api from '../api-v1';
import App from '../App';

async function assertNoAxeViolations(container: HTMLElement) {
  const results = await axe.run(container, {
    rules: {
      // JSDOM does not compute full stylesheet paint colors; CSS contrast ratios are verified separately
      'color-contrast': { enabled: false },
    },
  });
  expect(results.violations).toEqual([]);
}

const SAMPLE_GRAPH_SIM: SimulationTrace = {
  simulation_id: 'sim_graph_a11y',
  algorithm_id: 'floyd_warshall',
  topic_id: 'floyd_warshall',
  viz_type: 'graph_bfs',
  input: {},
  current_step: 1,
  total_steps: 2,
  current_state: {},
  operation_performed: 'relax',
  variables: {
    nodes: [
      { id: '0', x: 60, y: 60 },
      { id: '1', x: 180, y: 60 },
    ],
    edges: [['0', '1']],
    edge_weights: { '0->1': 3 },
    visited: ['0'],
    queue: ['1'],
    current: '0',
    table: [
      [0, 3],
      [null, 0],
    ],
  },
  data_structure_state: {},
  explanation: 'Inspect edge (0, 1)',
  completion_status: 'in_progress',
  is_completed: false,
  complexity_metadata: { time_best: 'O(V^3)', time_average: 'O(V^3)', time_worst: 'O(V^3)', space: 'O(V^2)', notes: 'All pairs.' },
  steps: [
    {
      step_index: 1,
      operation_performed: 'relax',
      explanation: 'Inspect edge (0, 1)',
      variables: {
        nodes: [
          { id: '0', x: 60, y: 60 },
          { id: '1', x: 180, y: 60 },
        ],
        edges: [['0', '1']],
        edge_weights: { '0->1': 3 },
        visited: ['0'],
        queue: ['1'],
        current: '0',
        table: [
          [0, 3],
          [null, 0],
        ],
      },
      data_structure_state: {},
      state: {},
    },
  ],
  is_deterministic: true,
  created_at: '2026-12-05T10:00:00Z',
  updated_at: '2026-12-05T10:00:00Z',
};

describe('WCAG 2.1 AA Automated Accessibility Audit', () => {
  it('passes axe-core on full App navigation, skip link, breadcrumbs, and Challenge flow', async () => {
    vi.spyOn(v1Api, 'loadIdentity').mockResolvedValue({
      user_id: 'u1',
      username: null,
      email: null,
      display_name: 'Guest Learner',
      is_guest: true,
      preferred_language: 'python',
      learner_level: 'beginner',
      created_at: '2026-12-05T10:00:00Z',
    });
    vi.spyOn(v1Api, 'listCategories').mockResolvedValue([]);
    vi.spyOn(v1Api, 'listTopics').mockResolvedValue([]);
    vi.spyOn(v1Api, 'getProgress').mockResolvedValue({
      user_id: 'u1',
      topics_started: 0,
      topics_mastered: 0,
      total_sessions: 0,
      total_problems_solved: 0,
      total_assessments_completed: 0,
      topics: [],
    });
    vi.spyOn(v1Api, 'getRecommendations').mockResolvedValue([]);
    vi.spyOn(v1Api, 'listSessions').mockResolvedValue([]);
    vi.spyOn(v1Api, 'getLanguages').mockResolvedValue({
      execution_mode: 'disabled',
      execution_available: false,
      languages: [],
    });

    const { container } = render(<App />);

    const skipLink = await screen.findByRole('link', { name: 'Skip to main content' });
    expect(skipLink).toHaveAttribute('href', '#main-content');
    expect(screen.getByRole('navigation', { name: 'Breadcrumb' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Home' })).toHaveAttribute('aria-current', 'page');

    await assertNoAxeViolations(container);

    fireEvent.click(screen.getByRole('button', { name: 'Explore DSA' }));
    expect(screen.getByRole('button', { name: 'Explore DSA' })).toHaveAttribute('aria-current', 'page');
    await assertNoAxeViolations(container);
  });

  it('passes axe-core on TutorPanel modal dialog and restores focus on Esc', async () => {
    const { container } = render(
      <TutorPanel
        session={{
          session_id: 's1',
          user_id: 'u1',
          topic_id: 'binary_search',
          topic_title: 'Binary Search',
          custom_topic: null,
          custom_question: null,
          language: 'python',
          learner_level: 'beginner',
          current_lesson_id: null,
          learning_mode: 'guided',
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
        }}
        topic={null}
        messages={[]}
        streamingText=""
        chatInput=""
        setChatInput={vi.fn()}
        selectedMode="guided"
        setSelectedMode={vi.fn()}
        busy={false}
        onSubmit={vi.fn((e) => e.preventDefault())}
      />,
    );

    await assertNoAxeViolations(container);

    const openBtn = screen.getByRole('button', { name: /open ai tutor in full screen/i });
    fireEvent.click(openBtn);
    const dialog = screen.getByRole('dialog');
    expect(dialog).toHaveAttribute('aria-modal', 'true');
    await assertNoAxeViolations(container);

    fireEvent.keyDown(window, { key: 'Escape' });
    expect(document.activeElement).toBe(openBtn);
  });

  it('passes axe-core on SimulationStage Graph + Matrix, MarkdownContent, and ChallengeCompanion', async () => {
    const { container: graphContainer } = render(
      <SimulationStage simulation={SAMPLE_GRAPH_SIM} sceneUnavailable={true} onSceneUnavailable={vi.fn()} />,
    );
    expect(graphContainer.querySelector('svg title')).toBeInTheDocument();
    expect(graphContainer.querySelector('svg desc')).toBeInTheDocument();
    await assertNoAxeViolations(graphContainer);

    const md = [
      '| Step | Mid |',
      '| --- | --- |',
      '| 1 | 4 |',
      '',
      '```python',
      'mid = (low + high) // 2',
      '```',
      '',
      'Read [Binary Search guide](https://example.com/bs).',
    ].join('\n');
    const { container: mdContainer } = render(<MarkdownContent content={md} />);
    expect(screen.getByText(/opens in a new tab/i)).toBeInTheDocument();
    await assertNoAxeViolations(mdContainer);

    vi.spyOn(challengeApi, 'createSession').mockResolvedValue({
      session_id: 'c1',
      module_id: 'binary_search',
      run_status: 'active',
      turns_used: 0,
      max_turns: 3,
      turns_remaining: 3,
      hints_used: 0,
      max_hints: 2,
      hints_remaining: 2,
      clarification_used: false,
      max_clarifications: 1,
      solution_revealed: false,
      action: 'ask_clarification',
      hint_number: null,
      tutor_message: 'Ready!',
      worked_solution: null,
      understanding_level: null,
      summary: null,
      visualization: {
        viz_type: 'binary_search',
        mode: 'practice_overview',
        title: 'Binary Search',
        array: [3, 8, 12],
        target: 8,
        steps: [{ step_index: 0, title: 'Start', narration: 'Ready', state: {} }],
        active_step_index: 0,
        is_spoiler_free: true,
        counts_as_hint: false,
      },
      history: [],
      problem: {
        module_id: 'binary_search',
        title: 'Binary Search',
        learning_objective: 'Trace binary search.',
        prompt: 'Find 8 in [3, 8, 12].',
        requirements: ['Step by step'],
        array: [3, 8, 12],
        target: 8,
        core_rules: ['mid = floor((low+high)/2)'],
        important_points: ['Sorted input'],
      },
      provider_status: 'live',
      is_fallback: false,
      fallback_notice: null,
    });
    const { container: challengeContainer } = render(<ChallengeCompanion onExploreTopics={vi.fn()} />);
    await screen.findByRole('heading', { name: 'Binary Search Companion' });
    await assertNoAxeViolations(challengeContainer);
  });
});
