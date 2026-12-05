export type ApiLanguage = 'python' | 'javascript' | 'cpp' | 'java';
export type LearnerLevel = 'beginner' | 'intermediate' | 'advanced';
export type LearningMode = 'teaching' | 'guided' | 'practice' | 'debugging' | 'revision' | 'deep_dive';
export type ImplementationStatus = 'full' | 'guided' | 'catalog_only';
export type MasteryLevel = 'not_started' | 'in_progress' | 'practicing' | 'proficient' | 'mastered';

export interface ApiMeta {
  request_id: string;
  timestamp: string;
  pagination: { page: number; page_size: number; total_items: number; total_pages: number; has_next: boolean; has_prev: boolean } | null;
}

export interface ApiEnvelope<T> { success: true; data: T; meta: ApiMeta }
export interface UserProfile {
  user_id: string;
  username: string | null;
  email: string | null;
  display_name: string;
  is_guest: boolean;
  preferred_language: ApiLanguage;
  learner_level: LearnerLevel;
  created_at: string;
}
export interface AuthTokenResponse { access_token: string; token_type: 'bearer'; expires_at: string; user: UserProfile }
export interface CategorySummary {
  category_id: string; name: string; description: string; order_index: number; icon: string;
  topic_count: number; implemented_topic_count: number;
}
export interface TopicCapabilities {
  lesson: boolean; simulator: boolean; visualization: boolean; practice_problems: boolean;
  assessment: boolean; tutor: boolean; deterministic_verification: boolean;
}
export interface TopicSummary {
  topic_id: string; category_id: string; category_name: string; title: string; slug: string; summary: string;
  difficulty: LearnerLevel; implementation_status: ImplementationStatus; is_featured: boolean; featured_rank: number | null;
  capabilities: TopicCapabilities; complexity_time: string; complexity_space: string; estimated_minutes: number;
  tags: string[]; prerequisite_ids: string[]; learning_objectives: string[]; lesson_count: number; problem_count: number;
}
export interface TopicDetail extends TopicSummary {
  prerequisites: Array<{ topic_id: string; title: string; category_id: string; difficulty: LearnerLevel; implementation_status: ImplementationStatus; strength: 'required' | 'recommended' }>;
  recommended_next_topic_ids: string[];
}
export interface LessonSummary {
  lesson_id: string; topic_id: string; title: string; summary: string; difficulty: LearnerLevel;
  estimated_minutes: number; order_index: number; implementation_status: ImplementationStatus; learning_objectives: string[];
}
export interface LessonDetail extends LessonSummary {
  sections: Array<{ section_id: string; kind: string; title: string; content: string; key_takeaways: string[] }>;
  examples: Array<{ title: string; input: Record<string, unknown>; walkthrough_steps: string[]; output: string; complexity_note: string }>;
  code_blocks: Record<string, string>;
  knowledge_checks: Array<{ check_id: string; question: string; question_type: string; options: string[]; correct_answer: string; explanation: string }>;
}
export interface LearningSession {
  session_id: string; user_id: string; topic_id: string | null; topic_title: string; custom_topic: string | null;
  custom_question: string | null; language: ApiLanguage; learner_level: LearnerLevel; current_lesson_id: string | null;
  learning_mode: LearningMode; status: 'active' | 'completed'; turns_used: number; max_turns?: number; hints_used: number; message_count: number;
  lessons_started: string[]; lessons_completed: string[]; active_simulation_id: string | null;
  simulator_state: Record<string, unknown> | null; misconceptions_observed: string[]; progress_snapshot: Record<string, unknown>;
  summary: Record<string, unknown> | null; created_at: string; updated_at: string; completed_at: string | null;
}
export interface TutorMessage {
  message_id: string; session_id: string; role: 'learner' | 'tutor' | 'system'; content: string; mode: LearningMode;
  pedagogical_intent: string; code_snippet: string | null; language: string | null; identified_concepts: string[];
  misconceptions: Array<{ code: string; title: string; confidence: number; remediation_focus: string }>;
  suggested_actions: Array<{ action_type: string; label: string; target_id: string | null; payload: Record<string, unknown> }>;
  references: { topic_id: string | null; lesson_ids: string[]; problem_ids: string[]; simulation_algorithm_id: string | null };
  is_fallback: boolean; fallback_notice: string | null; created_at: string;
}
export interface MessagesList { session_id: string; messages: TutorMessage[] }
export interface SimulationStep {
  step_index: number; operation_performed: string; explanation: string; variables: Record<string, unknown>;
  data_structure_state: Record<string, unknown>; state: Record<string, unknown>;
}
export interface SimulationTrace {
  simulation_id: string; algorithm_id: string; topic_id: string; viz_type: string; input: Record<string, unknown>;
  current_step: number; total_steps: number; current_state: Record<string, unknown>; operation_performed: string;
  variables: Record<string, unknown>; data_structure_state: Record<string, unknown>; explanation: string;
  completion_status: 'ready' | 'in_progress' | 'completed'; is_completed: boolean;
  complexity_metadata: { time_best: string; time_average: string; time_worst: string; space: string; notes: string };
  steps: SimulationStep[]; is_deterministic: boolean; created_at: string; updated_at: string;
}
export interface TopicVisualization {
  topic_id: string; supported: boolean; algorithm_id: string | null; viz_type: string | null;
  default_input: Record<string, unknown> | null; input_schema_description: string; sample_trace: SimulationTrace | null; message: string;
}
export interface ProblemSummary { problem_id: string; topic_id: string; title: string; difficulty: 'easy' | 'medium' | 'hard'; supported_languages: ApiLanguage[]; tags: string[] }
export interface ProblemDetail extends ProblemSummary {
  description: string; constraints: string[]; examples: Array<{ input: Record<string, unknown>; output: unknown; explanation: string }>;
  hints: string[]; starter_code: Record<string, string>; expected_output_format: string; function_name: string;
  public_test_count: number; hidden_test_count: number;
}
export interface SubmissionResponse {
  submission_id: string; problem_id: string; user_id: string; session_id: string | null; language: ApiLanguage;
  status: 'accepted' | 'wrong_answer' | 'runtime_error' | 'compilation_error' | 'time_limit_exceeded' | 'memory_limit_exceeded' | 'evaluation_unavailable';
  passed_count: number; total_count: number; hidden_passed_count: number; hidden_total_count: number;
  public_results: Array<{ case_index: number; is_hidden: boolean; passed: boolean; input: Record<string, unknown> | null; expected_output: unknown; actual_output: unknown; error: string | null }>;
  execution_time_ms: number; stdout: string; stderr: string; error_message: string | null; created_at: string;
}
export interface CodeRunResponse {
  language: string; status: 'completed' | 'runtime_error' | 'compilation_error' | 'time_limit_exceeded' | 'memory_limit_exceeded' | 'blocked' | 'execution_unavailable';
  accepted: boolean; isolation_level: 'docker' | 'local_restricted' | 'disabled'; stdout: string; stderr: string;
  exit_code: number | null; execution_time_ms: number; timed_out: boolean; blocked_reason: string | null;
}
export interface ProgressSummary {
  user_id: string; topics_started: number; topics_mastered: number; total_sessions: number; total_problems_solved: number;
  total_assessments_completed: number; topics: Array<{ topic_id: string; topic_title: string; category_id: string; status: MasteryLevel;
    lessons_started_count: number; lessons_completed_count: number; sessions_count: number; messages_count: number;
    simulations_count: number; problems_attempted: number; problems_solved: number; assessments_completed: number;
    average_assessment_score: number; best_assessment_score: number; hints_requested: number;
    misconception_counts: Record<string, number>; needs_revision: boolean; last_activity_at: string }>;
}
export interface Recommendation {
  topic_id: string; title: string; category_id: string; difficulty: LearnerLevel; reason: string; priority: number;
  action_type: 'start_featured' | 'revise_weak_topic' | 'continue_progress' | 'learn_next_topic'; prerequisites_satisfied: boolean;
}
export interface CodeLanguageInfo { language: ApiLanguage; display_name: string; runtime_available: boolean; execution_enabled: boolean; isolation_level: 'docker' | 'local_restricted' | 'disabled'; version_hint: string }
export interface LanguagesResponse { execution_mode: 'disabled' | 'docker' | 'local_restricted'; execution_available: boolean; languages: CodeLanguageInfo[] }
