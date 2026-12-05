import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import App from './App';
import type { HealthResponse, InteractionResponse, ModulesCatalogResponse, SandboxRunResult } from './types';

const BASE_PROBLEM = {
  module_id: 'binary_search',
  title: 'Binary Search',
  category: 'Searching',
  difficulty: 'Beginner',
  viz_type: 'binary_search',
  learning_objective: 'Explain how Binary Search works on a sorted array.',
  prompt: 'Locate 31 in [3, 8, 12, 17, 23, 31, 38, 42, 56].',
  requirements: ['Initial low and high', 'Each mid and array[mid]', 'Boundary updates', 'Final index', 'Count inspected'],
  array: [3, 8, 12, 17, 23, 31, 38, 42, 56],
  target: 31,
  core_rules: ['mid = floor((low + high) / 2)'],
  important_points: ['Input must be sorted in ascending order.'],
  starter_code: {
    python: 'print("py-ready")',
    javascript: 'console.log("js-ready")',
  },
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
          decision: 'Set low = 5',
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
          decision: 'Set high = 5',
          inspected_count: 2,
          element_states: ['discarded', 'discarded', 'discarded', 'discarded', 'discarded', 'active', 'mid', 'active', 'active'],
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
      worked_solution: 'Iteration 1...',
      is_fallback: false,
    },
  ],
};

const MODULES_MOCK: ModulesCatalogResponse = {
  default_module: 'binary_search',
  modules: [
    { module_id: 'binary_search', title: 'Binary Search', category: 'Searching', difficulty: 'Beginner', viz_type: 'binary_search' },
    { module_id: 'bubble_sort', title: 'Sorting — Bubble Sort Trace', category: 'Sorting', difficulty: 'Beginner', viz_type: 'sorting' },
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

  it('renders GitHub-style product UI, handles Show Solution, animation playback, Start New Run, and multi-language code execution without test cases', async () => {
    const sandboxResult: SandboxRunResult = {
      language: 'javascript',
      accepted: true,
      blocked_reason: null,
      stdout: 'js-ready\n',
      stderr: '',
      exit_code: 0,
      execution_time_ms: 15,
      timed_out: false,
    };

    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.endsWith('/api/health')) return new Response(JSON.stringify(HEALTH_MOCK), { status: 200 });
      if (url.endsWith('/api/modules')) return new Response(JSON.stringify(MODULES_MOCK), { status: 200 });
      if (url.endsWith('/api/sessions')) return new Response(JSON.stringify(INITIAL_SESSION), { status: 201 });
      if (url.endsWith('/interact')) return new Response(JSON.stringify(REVEALED_SESSION), { status: 200 });
      if (url.endsWith('/reset')) return new Response(JSON.stringify(INITIAL_SESSION), { status: 200 });
      if (url.endsWith('/api/sandbox/execute')) return new Response(JSON.stringify(sandboxResult), { status: 200 });
      return new Response('not found', { status: 404 });
    });
    vi.stubGlobal('fetch', fetchMock);

    render(<App />);

    await waitFor(() => {
      expect(screen.getByTestId('turn-counter')).toHaveTextContent('Turns: 0 / 3');
    });

    // No frontend test-case runner exists
    expect(screen.queryByText(/Run Concept Card Test Cases/i)).not.toBeInTheDocument();

    // Switch sandbox language & run code on server
    const langSelect = screen.getByLabelText(/Select programming language/i);
    fireEvent.change(langSelect, { target: { value: 'javascript' } });
    fireEvent.click(screen.getByRole('button', { name: /Run Code/i }));
    await waitFor(() => {
      expect(screen.getByText(/js-ready/i)).toBeInTheDocument();
    });

    // Trigger Show Solution & step through animation
    fireEvent.click(screen.getByRole('button', { name: /Show Solution/i }));
    await waitFor(() => {
      expect(screen.getByText(/Understanding Level: Getting Started/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/Step 1 of 2/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /Next iteration/i }));
    expect(screen.getByText(/Step 2 of 2/i)).toBeInTheDocument();

    // Start New Run resets state
    fireEvent.click(screen.getAllByRole('button', { name: /Start New Run/i })[0]);
    await waitFor(() => {
      expect(screen.getByTestId('turn-counter')).toHaveTextContent('Turns: 0 / 3');
    });
    expect(screen.queryByText(/Understanding Level:/i)).not.toBeInTheDocument();
  });
});
