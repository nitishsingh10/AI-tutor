import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import App from './App';
import type { HealthResponse, InteractionResponse } from './types';

const BASE_PROBLEM = {
  module_id: 'binary_search',
  title: 'Binary Search',
  learning_objective: 'Explain how Binary Search works on a sorted array.',
  prompt: 'Locate 31.',
  requirements: ['Initial low and high', 'Each mid and array[mid]', 'Boundary updates', 'Final index', 'Count inspected'],
  array: [3, 8, 12, 17, 23, 31, 38, 42, 56],
  target: 31,
  core_rules: ['mid = floor((low + high) / 2)'],
  important_points: ['Input must be sorted in ascending order.'],
};

const INITIAL_SESSION: InteractionResponse = {
  session_id: 'sess-1',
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
          comparison: '',
          decision: '',
          next_low: null,
          next_high: null,
          found: false,
          inspected_count: 0,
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

const REVEALED_SESSION: InteractionResponse = {
  ...INITIAL_SESSION,
  run_status: 'completed',
  turns_used: 1,
  turns_remaining: 2,
  solution_revealed: true,
  action: 'reveal_solution',
  tutor_message: 'Here is the worked solution.',
  worked_solution: 'Iteration 1: mid=4 (23), low=5. Iteration 2: mid=6 (38), high=5. Iteration 3: mid=5 (31), found.',
  understanding_level: 'Getting Started',
  summary: {
    understanding_level: 'Getting Started',
    label_explanation: 'Assigned Getting Started because the worked solution was requested.',
    demonstrated_strengths: [],
    missing_understanding: ['Complete Binary Search trace'],
    next_step_recommendation: 'Practise tracing low, high, and mid step by step.',
  },
  visualization: {
    ...INITIAL_SESSION.visualization,
    mode: 'full_solution_trace',
    title: 'Complete Binary Search Execution Trace',
    is_spoiler_free: false,
    steps: [
      {
        step_index: 0,
        title: 'Iteration 1',
        narration: 'mid=4, val=23 < 31 -> low=5',
        state: {
          iteration: 1,
          low: 0,
          high: 8,
          mid: 4,
          mid_value: 23,
          target: 31,
          comparison: '23 < 31',
          decision: 'Set low = 5',
          next_low: 5,
          next_high: 8,
          found: false,
          inspected_count: 1,
          element_states: ['active', 'active', 'active', 'active', 'mid', 'active', 'active', 'active', 'active'],
        },
      },
      {
        step_index: 1,
        title: 'Iteration 2',
        narration: 'mid=6, val=38 > 31 -> high=5',
        state: {
          iteration: 2,
          low: 5,
          high: 8,
          mid: 6,
          mid_value: 38,
          target: 31,
          comparison: '38 > 31',
          decision: 'Set high = 5',
          next_low: 5,
          next_high: 5,
          found: false,
          inspected_count: 2,
          element_states: ['discarded', 'discarded', 'discarded', 'discarded', 'discarded', 'active', 'mid', 'active', 'active'],
        },
      },
      {
        step_index: 2,
        title: 'Iteration 3',
        narration: 'mid=5, val=31 == 31 -> found',
        state: {
          iteration: 3,
          low: 5,
          high: 5,
          mid: 5,
          mid_value: 31,
          target: 31,
          comparison: '31 == 31',
          decision: 'Target found',
          next_low: 5,
          next_high: 5,
          found: true,
          inspected_count: 3,
          element_states: ['discarded', 'discarded', 'discarded', 'discarded', 'discarded', 'found', 'discarded', 'discarded', 'discarded'],
        },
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
      worked_solution: 'Iteration 1: mid=4...',
      is_fallback: false,
    },
  ],
};

const HEALTH_MOCK: HealthResponse = {
  status: 'ok',
  provider: { provider: 'mistral', model: 'mistral-small-latest', configured: true, status: 'ready' },
  active_module: 'binary_search',
};

describe('App', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('renders persistent problem, handles Show Solution, visualizer steps, and Start New Run', async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.endsWith('/api/health')) {
        return new Response(JSON.stringify(HEALTH_MOCK), { status: 200 });
      }
      if (url.endsWith('/api/sessions')) {
        return new Response(JSON.stringify(INITIAL_SESSION), { status: 201 });
      }
      if (url.endsWith('/interact')) {
        return new Response(JSON.stringify(REVEALED_SESSION), { status: 200 });
      }
      if (url.endsWith('/reset')) {
        return new Response(JSON.stringify(INITIAL_SESSION), { status: 200 });
      }
      return new Response('not found', { status: 404 });
    });
    vi.stubGlobal('fetch', fetchMock);

    render(<App />);

    await waitFor(() => {
      expect(screen.getByTestId('turn-counter')).toHaveTextContent('Turns: 0 / 3');
    });
    expect(screen.getByText(/Concept Card — Binary Search/i)).toBeInTheDocument();
    expect(screen.getByText(/Spoiler-Free View/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Show Solution/i }));

    await waitFor(() => {
      expect(screen.getByText(/Understanding Level: Getting Started/i)).toBeInTheDocument();
    });
    expect(screen.getByTestId('turn-counter')).toHaveTextContent('Turns: 1 / 3');
    expect(screen.getByText(/Step 1 of 3/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Next iteration/i }));
    expect(screen.getByText(/Step 2 of 3/i)).toBeInTheDocument();

    const resetBtns = screen.getAllByRole('button', { name: /Start New Run/i });
    fireEvent.click(resetBtns[0]);

    await waitFor(() => {
      expect(screen.getByTestId('turn-counter')).toHaveTextContent('Turns: 0 / 3');
    });
    expect(screen.queryByText(/Understanding Level:/i)).not.toBeInTheDocument();
  });

  it('displays fallback notice and updates hint counter on hint response', async () => {
    const HINT_SESSION: InteractionResponse = {
      ...INITIAL_SESSION,
      turns_used: 1,
      turns_remaining: 2,
      hints_used: 1,
      hints_remaining: 1,
      action: 'give_hint',
      hint_number: 1,
      tutor_message: 'Start at low=0 and high=8 and find mid.',
      provider_status: 'fallback_active',
      is_fallback: true,
      fallback_notice: 'Primary AI provider unavailable; transparent emergency fallback active.',
      visualization: {
        ...INITIAL_SESSION.visualization,
        mode: 'guided_step_focus',
        title: 'Guided Focus — Hint 1',
        counts_as_hint: true,
        is_spoiler_free: false,
      },
      history: [
        {
          turn_number: 1,
          learner_message: 'It checks every element one by one.',
          action: 'give_hint',
          hint_number: 1,
          tutor_message: 'Start at low=0 and high=8 and find mid.',
          worked_solution: null,
          is_fallback: true,
        },
      ],
    };

    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.endsWith('/api/health')) return new Response(JSON.stringify(HEALTH_MOCK), { status: 200 });
        if (url.endsWith('/api/sessions')) return new Response(JSON.stringify(INITIAL_SESSION), { status: 201 });
        if (url.endsWith('/interact')) return new Response(JSON.stringify(HINT_SESSION), { status: 200 });
        return new Response('not found', { status: 404 });
      }),
    );

    render(<App />);
    await waitFor(() => expect(screen.getByTestId('turn-counter')).toBeInTheDocument());

    const input = screen.getByLabelText(/Your Explanation/i);
    fireEvent.change(input, { target: { value: 'It checks every element one by one.' } });
    fireEvent.click(screen.getByRole('button', { name: /Submit Response/i }));

    await waitFor(() => {
      expect(screen.getByTestId('hint-counter')).toHaveTextContent('Hints: 1 / 2');
    });
    expect(screen.getByText(/Primary AI provider unavailable/i)).toBeInTheDocument();
    expect(screen.getByText(/Guided Hint View/i)).toBeInTheDocument();
  });
});
