export type RunStatus = 'active' | 'completed';

export type TutorAction =
  | 'ask_clarification'
  | 'give_hint'
  | 'redirect'
  | 'reveal_solution'
  | 'complete_summary';

export type UnderstandingLevel =
  | 'Demonstrated Understanding'
  | 'Developing'
  | 'Getting Started';

export type VisualizationMode =
  | 'practice_overview'
  | 'guided_step_focus'
  | 'full_solution_trace';

export type ArrayElementState = 'active' | 'mid' | 'found' | 'discarded';

export interface BinarySearchVizState {
  iteration: number;
  low: number | null;
  high: number | null;
  mid: number | null;
  mid_value: number | null;
  target: number;
  comparison: string;
  decision: string;
  next_low: number | null;
  next_high: number | null;
  found: boolean;
  inspected_count: number;
  element_states: ArrayElementState[];
}

export interface VisualizationStep {
  step_index: number;
  title: string;
  narration: string;
  state: BinarySearchVizState;
}

export interface VisualizationSpec {
  viz_type: string;
  mode: VisualizationMode;
  title: string;
  array: number[];
  target: number;
  steps: VisualizationStep[];
  active_step_index: number;
  is_spoiler_free: boolean;
  counts_as_hint: boolean;
}

export interface LearningSummary {
  understanding_level: UnderstandingLevel;
  label_explanation: string;
  demonstrated_strengths: string[];
  missing_understanding: string[];
  next_step_recommendation: string;
}

export interface TurnRecord {
  turn_number: number;
  learner_message: string;
  action: TutorAction;
  hint_number: number | null;
  tutor_message: string;
  worked_solution: string | null;
  is_fallback: boolean;
}

export interface PublicProblem {
  module_id: string;
  title: string;
  learning_objective: string;
  prompt: string;
  requirements: string[];
  array: number[];
  target: number;
  core_rules: string[];
  important_points: string[];
}

export interface InteractionResponse {
  session_id: string;
  module_id: string;
  run_status: RunStatus;
  turns_used: number;
  max_turns: number;
  turns_remaining: number;
  hints_used: number;
  max_hints: number;
  hints_remaining: number;
  clarification_used: boolean;
  max_clarifications: number;
  solution_revealed: boolean;
  action: TutorAction;
  hint_number: number | null;
  tutor_message: string;
  worked_solution: string | null;
  understanding_level: UnderstandingLevel | null;
  summary: LearningSummary | null;
  visualization: VisualizationSpec;
  history: TurnRecord[];
  problem: PublicProblem;
  provider_status: string;
  is_fallback: boolean;
  fallback_notice: string | null;
}

export interface SandboxTestCaseResult {
  array: number[];
  target: number;
  expected: number;
  actual: number | null;
  passed: boolean;
  error: string | null;
}

export interface SandboxEvaluationResult {
  accepted: boolean;
  passed_count: number;
  total_count: number;
  results: SandboxTestCaseResult[];
  error: string | null;
}

export interface HealthResponse {
  status: string;
  provider: {
    provider: string;
    model: string;
    configured: boolean;
    status: string;
  };
  active_module: string;
}
