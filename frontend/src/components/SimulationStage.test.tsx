import { render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import SimulationStage from './SimulationStage';
import type { SimulationTrace } from '../types-v1';

const BASE_GRAPH_TRACE: SimulationTrace = {
  simulation_id: 'sim_dij',
  algorithm_id: 'dijkstras_algorithm',
  topic_id: 'dijkstras_algorithm',
  viz_type: 'graph_bfs',
  input: { nodes: ['A', 'B', 'C'], edges: [['A', 'B', 4], ['A', 'C', 2], ['C', 'B', 1]], start: 'A' },
  current_step: 1,
  total_steps: 2,
  current_state: {},
  operation_performed: 'settle_and_relax',
  variables: {
    distances: { A: 0, B: 3, C: 2 },
  },
  data_structure_state: {
    nodes: [
      { id: 'A', x: 90, y: 55 },
      { id: 'B', x: 270, y: 55 },
      { id: 'C', x: 180, y: 190 },
    ],
    edges: [['A', 'B'], ['A', 'C'], ['C', 'B']],
    edge_weights: { 'A->B': 4, 'A->C': 2, 'C->B': 1 },
    visited: ['A', 'C'],
    queue: ['B'],
  },
  explanation: 'Relax C->B (2+1=3).',
  completion_status: 'in_progress',
  is_completed: false,
  complexity_metadata: {
    time_best: 'O((V + E) log V)',
    time_average: 'O((V + E) log V)',
    time_worst: 'O((V + E) log V)',
    space: 'O(V + E)',
    notes: 'Dijkstra',
  },
  steps: [
    {
      step_index: 1,
      operation_performed: 'settle_and_relax',
      explanation: 'Relax C->B (2+1=3).',
      variables: { distances: { A: 0, B: 3, C: 2 }, mst_edges: [['A', 'C', 2]], total_weight: 2 },
      data_structure_state: {
        nodes: [
          { id: 'A', x: 90, y: 55 },
          { id: 'B', x: 270, y: 55 },
          { id: 'C', x: 180, y: 190 },
        ],
        edges: [['A', 'B'], ['A', 'C'], ['C', 'B']],
        edge_weights: { 'A->B': 4, 'A->C': 2, 'C->B': 1 },
        visited: ['A', 'C'],
        queue: ['B'],
      },
      state: {
        current: 'C',
        nodes: [
          { id: 'A', x: 90, y: 55 },
          { id: 'B', x: 270, y: 55 },
          { id: 'C', x: 180, y: 190 },
        ],
        edges: [['A', 'B'], ['A', 'C'], ['C', 'B']],
        visited: ['A', 'C'],
        queue: ['B'],
      },
    },
  ],
  is_deterministic: true,
  created_at: '2026-12-05T10:00:00Z',
  updated_at: '2026-12-05T10:00:00Z',
};

describe('SimulationStage', () => {
  it('renders graph SVG nodes, weights, distances, and legend for graph_bfs traces', () => {
    render(
      <SimulationStage
        simulation={BASE_GRAPH_TRACE}
        sceneUnavailable={false}
        onSceneUnavailable={vi.fn()}
      />,
    );

    expect(screen.getByRole('img', { name: /dijkstras algorithm graph execution trace/i })).toBeInTheDocument();
    expect(screen.getByText('d=0')).toBeInTheDocument();
    expect(screen.getByText('d=3')).toBeInTheDocument();
    expect(screen.getByText('4')).toBeInTheDocument();
    expect(screen.getByText(/A → C/)).toBeInTheDocument();
  });

  it('renders distance matrix for Floyd-Warshall and MST weight for Kruskal', () => {
    const fwTrace: SimulationTrace = {
      ...BASE_GRAPH_TRACE,
      algorithm_id: 'floyd_warshall',
      topic_id: 'floyd_warshall',
      variables: { matrix: [[0, 3, 2], [null, 0, 1], [null, null, 0]], total_weight: 3 },
      steps: [
        {
          ...BASE_GRAPH_TRACE.steps[0],
          variables: { matrix: [[0, 3, 2], [null, 0, 1], [null, null, 0]], total_weight: 3 },
          state: {
            nodes: BASE_GRAPH_TRACE.data_structure_state.nodes,
            edges: BASE_GRAPH_TRACE.data_structure_state.edges,
            visited: ['A'],
            queue: ['B', 'C'],
          },
        },
      ],
    };
    render(<SimulationStage simulation={fwTrace} sceneUnavailable={false} onSceneUnavailable={vi.fn()} />);
    expect(screen.getByLabelText('All-pairs distance matrix')).toBeInTheDocument();
    expect(screen.getByText(/MST Weight:/)).toBeInTheDocument();
  });
});
