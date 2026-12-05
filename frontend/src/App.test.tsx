import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import App from './App';
import type { InteractionResponse, PublicProblem } from './types';

const BASE_PROBLEM: PublicProblem = {
  module_id: 'binary_search',
  title: 'Binary Search',
  category: 'Searching',
  difficulty: 'Beginner',
  viz_type: 'binary_search',
  learning_objective: 'Explain how Binary Search works on a sorted array.',
  prompt: 'Consider the following sorted array: [3, 8, 12, 17, 23, 31, 38, 42, 56]. Target: 31.',
  requirements: ['Initial low and high', 'Each mid and array[mid]', 'Boundary updates', 'Final index', 'Count inspected'],
  array: [3, 8, 12, 17, 23, 31, 38, 42, 56],
  target: 31,
  core_rules: ['mid = floor((low + high) / 2)'],
  important_points: ['Input must be sorted in ascending order.'],
  starter_code: {
    python: 'def binary_search(arr, target):\n    return 5',
  },
};

const INITIAL_CHALLENGE: InteractionResponse = {
  session_id: 'sess-bs-1',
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
  tutor_message: 'Welcome!',
  worked_solution: null,
  understanding_level: null,
  summary: null,
  visualization: {
    viz_type: 'binary_search',
    mode: 'practice_overview',
    title: 'Binary Search Workspace',
    array: [3, 8, 12, 17, 23, 31, 38, 42, 56],
    target: 31,
    steps: [
      {
        step_index: 0,
        title: 'Practice Problem',
        narration: 'Sorted array of 9 elements.',
        state: {
          iteration: 0,
          low: null,
          high: null,
          mid: null,
          mid_value: null,
          target: 31,
          element_states: Array(9).fill('active'),
        },
      },
    ],
    active_step_index: 0,
    is_spoiler_free: true,
    counts_as_hint: false,
  },
  history: [],
  problem: BASE_PROBLEM,
  provider_status: 'live',
  is_fallback: false,
  fallback_notice: null,
};

const REVEALED_CHALLENGE: InteractionResponse = {
  ...INITIAL_CHALLENGE,
  run_status: 'completed',
  turns_used: 1,
  turns_remaining: 2,
  solution_revealed: true,
  action: 'reveal_solution',
  tutor_message: 'Here is the worked solution.',
  worked_solution: 'Iteration 1: mid=4 (23), low=5. Iteration 2: mid=6 (38), high=5. Iteration 3: mid=5 (31), found at index 5.',
  understanding_level: 'Getting Started',
  summary: {
    understanding_level: 'Getting Started',
    label_explanation: 'Assigned Getting Started because the worked solution was requested.',
    demonstrated_strengths: [],
    missing_understanding: ['Complete Binary Search trace'],
    next_step_recommendation: 'Practise tracing low, high, and mid step by step.',
  },
  visualization: {
    ...INITIAL_CHALLENGE.visualization,
    mode: 'full_solution_trace',
    is_spoiler_free: false,
    steps: [
      INITIAL_CHALLENGE.visualization.steps[0],
      {
        step_index: 1,
        title: 'Iteration 1',
        narration: 'Inspect mid=4 (23). Set low=5.',
        state: { iteration: 1, low: 0, high: 8, mid: 4, mid_value: 23, target: 31, element_states: Array(9).fill('active') },
      },
    ],
  },
  history: [
    {
      turn_number: 1,
      learner_message: '[Clicked Show Solution]',
      action: 'reveal_solution',
      hint_number: null,
      tutor_message: 'Here is the worked solution.',
      worked_solution: 'Iteration 1: mid=4 (23), low=5. Iteration 2: mid=6 (38), high=5. Iteration 3: mid=5 (31), found at index 5.',
      is_fallback: false,
    },
  ],
};

function okEnvelope(data: unknown) {
  return new Response(
    JSON.stringify({
      success: true,
      data,
      meta: { request_id: 'req-1', timestamp: '2026-12-05T10:00:00Z', pagination: null },
    }),
    { status: 200 },
  );
}

describe('App integration flow', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    window.localStorage.clear();
  });

  it('loads TraceLab home without login, opens Binary Search Challenge, supports Show Solution and Start New Run, and browses DSA catalog', async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.endsWith('/api/v1/auth/guest')) {
        return okEnvelope({
          access_token: 'guest-token',
          token_type: 'bearer',
          expires_at: '2026-12-06T10:00:00Z',
          user: {
            user_id: 'usr-1',
            username: null,
            email: null,
            display_name: 'Guest Learner',
            is_guest: true,
            preferred_language: 'python',
            learner_level: 'beginner',
            created_at: '2026-12-05T10:00:00Z',
          },
        });
      }
      if (url.endsWith('/api/v1/categories')) {
        return okEnvelope([{ category_id: 'searching', name: 'Searching', description: 'Search algos', order_index: 1, icon: 'search', topic_count: 1, implemented_topic_count: 1 }]);
      }
      if (url.includes('/api/v1/topics?')) {
        return okEnvelope([
          {
            topic_id: 'binary_search',
            category_id: 'searching',
            category_name: 'Searching',
            title: 'Binary Search',
            slug: 'binary-search',
            summary: 'Locate a target by halving sorted search bounds.',
            difficulty: 'beginner',
            implementation_status: 'full',
            is_featured: true,
            featured_rank: 1,
            capabilities: { lesson: true, simulator: true, visualization: true, practice_problems: true, assessment: true, tutor: true, deterministic_verification: true },
            complexity_time: 'O(log n)',
            complexity_space: 'O(1)',
            estimated_minutes: 20,
            tags: ['searching'],
            prerequisite_ids: [],
            learning_objectives: ['Trace low, mid, high boundaries'],
            lesson_count: 1,
            problem_count: 1,
          },
        ]);
      }
      if (url.endsWith('/api/v1/users/me/progress')) {
        return okEnvelope({ user_id: 'usr-1', topics_started: 0, topics_mastered: 0, total_sessions: 0, total_problems_solved: 0, total_assessments_completed: 0, topics: [] });
      }
      if (url.endsWith('/api/v1/users/me/recommendations')) return okEnvelope([]);
      if (url.includes('/api/v1/sessions?')) return okEnvelope([]);
      if (url.endsWith('/api/v1/code/languages')) return okEnvelope({ execution_mode: 'disabled', execution_available: false, languages: [] });
      if (url.endsWith('/api/sessions')) return new Response(JSON.stringify(INITIAL_CHALLENGE), { status: 201 });
      if (url.endsWith('/interact')) return new Response(JSON.stringify(REVEALED_CHALLENGE), { status: 200 });
      if (url.endsWith('/reset')) return new Response(JSON.stringify(INITIAL_CHALLENGE), { status: 200 });
      return new Response('not found', { status: 404 });
    });
    vi.stubGlobal('fetch', fetchMock);

    render(<App />);

    const startChallengeBtn = await screen.findByRole('button', { name: /Start Binary Search Challenge/i });
    fireEvent.click(startChallengeBtn);

    expect(await screen.findByRole('heading', { name: 'Binary Search Companion' })).toBeInTheDocument();
    expect(screen.getByText(/target · 31/i)).toBeInTheDocument();

    fireEvent.click(screen.getAllByRole('button', { name: /Show Solution/i })[0]);
    await waitFor(() => expect(screen.getByText('Getting Started')).toBeInTheDocument());
    expect(screen.getByText(/Step 1 of 2/i)).toBeInTheDocument();

    fireEvent.click(screen.getAllByRole('button', { name: /Start New Run/i })[0]);
    await waitFor(() => expect(screen.queryByText('Getting Started')).not.toBeInTheDocument());

    fireEvent.click(screen.getByRole('button', { name: 'Explore DSA' }));
    expect(await screen.findByRole('heading', { name: 'Explore DSA' })).toBeInTheDocument();
  });
});
