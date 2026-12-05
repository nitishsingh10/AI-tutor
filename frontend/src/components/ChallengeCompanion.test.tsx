import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import * as api from '../api';
import type { InteractionResponse, PublicProblem } from '../types';
import { ChallengeCompanion } from './ChallengeCompanion';

const CHALLENGE_PROBLEM: PublicProblem = {
  module_id: 'binary_search',
  title: 'Binary Search',
  category: 'Searching',
  difficulty: 'Beginner',
  viz_type: 'binary_search',
  learning_objective: 'Explain how Binary Search works on a sorted array and trace boundaries.',
  prompt: 'Consider the following sorted array: [3, 8, 12, 17, 23, 31, 38, 42, 56]. Target: 31.',
  requirements: ['Initial low and high', 'Each mid and array[mid]', 'Boundary updates', 'Final index', 'Inspected count'],
  array: [3, 8, 12, 17, 23, 31, 38, 42, 56],
  target: 31,
  core_rules: ['mid = floor((low + high) / 2)'],
  important_points: ['Zero-based indexing.'],
};

const BASE_SESSION: InteractionResponse = {
  session_id: 'challenge-1',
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
  tutor_message: 'Ready when you are.',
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
        title: 'Initial range',
        narration: 'Nine sorted numbers ready to inspect.',
        state: { iteration: 0, low: null, high: null, mid: null, element_states: Array(9).fill('active') },
      },
    ],
    active_step_index: 0,
    is_spoiler_free: true,
    counts_as_hint: false,
  },
  history: [],
  problem: CHALLENGE_PROBLEM,
  provider_status: 'live',
  is_fallback: false,
  fallback_notice: null,
};

describe('ChallengeCompanion', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('keeps Concept Card problem visible and supports Show Solution + Start New Run', async () => {
    const createSpy = vi.spyOn(api, 'createSession').mockResolvedValue(BASE_SESSION);
    const submitSpy = vi.spyOn(api, 'submitInteraction').mockResolvedValue({
      ...BASE_SESSION,
      run_status: 'completed',
      turns_used: 1,
      turns_remaining: 2,
      solution_revealed: true,
      action: 'reveal_solution',
      worked_solution: 'mid=4 (23), low=5; mid=6 (38), high=5; mid=5 (31) found at index 5.',
      understanding_level: 'Getting Started',
      summary: {
        understanding_level: 'Getting Started',
        label_explanation: 'Assigned Getting Started because Show Solution was requested.',
        demonstrated_strengths: [],
        missing_understanding: ['Trace each iteration boundary update'],
        next_step_recommendation: 'Practise updating low = mid + 1 and high = mid - 1 manually.',
      },
      history: [
        {
          turn_number: 1,
          learner_message: '[Clicked Show Solution]',
          action: 'reveal_solution',
          hint_number: null,
          tutor_message: 'Here is the complete worked solution.',
          worked_solution: 'mid=4 (23), low=5; mid=6 (38), high=5; mid=5 (31) found at index 5.',
          is_fallback: false,
        },
      ],
    });
    const resetSpy = vi.spyOn(api, 'resetSession').mockResolvedValue(BASE_SESSION);

    render(<ChallengeCompanion onExploreTopics={vi.fn()} />);

    expect(await screen.findByRole('heading', { name: 'Binary Search Companion' })).toBeInTheDocument();
    expect(createSpy).toHaveBeenCalledWith({ module_id: 'binary_search' });
    expect(screen.getByText(/target · 31/i)).toBeInTheDocument();
    expect(screen.getByLabelText('Run limits and progress').textContent).toContain('0/3');

    const showButtons = screen.getAllByRole('button', { name: /show solution/i });
    fireEvent.click(showButtons[0]);

    await waitFor(() => expect(screen.getByText('Getting Started')).toBeInTheDocument());
    expect(submitSpy).toHaveBeenCalledWith('challenge-1', '', 'show_solution');
    expect(screen.getByText(/mid=4 \(23\), low=5/)).toBeInTheDocument();
    expect(screen.getByLabelText(/Your explanation/i)).toBeDisabled();

    fireEvent.click(screen.getAllByRole('button', { name: /start new run/i })[0]);
    await waitFor(() => expect(resetSpy).toHaveBeenCalledWith('challenge-1'));
    expect(screen.getByLabelText(/Your explanation/i)).not.toBeDisabled();
  });

  it('allows empty turn submissions for 3-turn enforcement and evaluates optional Python sandbox', async () => {
    vi.spyOn(api, 'createSession').mockResolvedValue(BASE_SESSION);
    const submitSpy = vi.spyOn(api, 'submitInteraction').mockResolvedValue({
      ...BASE_SESSION,
      turns_used: 1,
      turns_remaining: 2,
      action: 'redirect',
      tutor_message: 'Please provide your Binary Search explanation for [3, 8, 12, 17, 23, 31, 38, 42, 56].',
      history: [
        {
          turn_number: 1,
          learner_message: '   ',
          action: 'redirect',
          hint_number: null,
          tutor_message: 'Please provide your Binary Search explanation for [3, 8, 12, 17, 23, 31, 38, 42, 56].',
          worked_solution: null,
          is_fallback: false,
        },
      ],
    });
    const evalSpy = vi.spyOn(api, 'evaluateBinarySearchSandbox').mockResolvedValue({
      accepted: true,
      passed_count: 6,
      total_count: 6,
      results: [{ array: [3, 8, 12, 17, 23, 31, 38, 42, 56], target: 31, expected: 5, actual: 5, passed: true, error: null }],
      error: null,
    });

    render(<ChallengeCompanion onExploreTopics={vi.fn()} />);
    await screen.findByRole('heading', { name: 'Binary Search Companion' });

    fireEvent.click(screen.getByRole('button', { name: /submit answer/i }));
    await waitFor(() => expect(submitSpy).toHaveBeenCalledWith('challenge-1', '', 'submit'));
    expect(screen.getByText('[Empty submission]')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Test Binary Search Python Implementation/i }));
    fireEvent.click(screen.getByRole('button', { name: /Run 6 test cases/i }));
    await waitFor(() => expect(evalSpy).toHaveBeenCalled());
    expect(screen.getByText('All 6 test cases passed')).toBeInTheDocument();
  });
});
