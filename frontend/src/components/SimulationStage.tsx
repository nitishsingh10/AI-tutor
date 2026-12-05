import { lazy, Suspense } from 'react';
import { Eye, LoaderCircle } from 'lucide-react';
import type { SimulationTrace } from '../types-v1';

const ArrayScene3D = lazy(() => import('./ArrayScene3D'));
const SortingScene3D = lazy(() => import('./SortingScene3D'));

interface SimulationStageProps {
  simulation: SimulationTrace;
  sceneUnavailable: boolean;
  onSceneUnavailable: () => void;
}

interface GraphNodeCoord {
  id: string | number;
  x: number;
  y: number;
}

const DIRECTED_GRAPH_ALGS = new Set([
  'graph_bfs',
  'graph_dfs',
  'graph_cycle_detection',
  'topological_sorting',
  'dijkstras_algorithm',
  'bellman_ford',
  'floyd_warshall',
  'union_find',
]);

function asArray<T = unknown>(val: unknown): T[] {
  return Array.isArray(val) ? (val as T[]) : [];
}

function asRecord(val: unknown): Record<string, unknown> {
  return val && typeof val === 'object' && !Array.isArray(val) ? (val as Record<string, unknown>) : {};
}

function formatWeight(val: unknown): string {
  if (val === null || val === undefined) return '∞';
  return String(val);
}

export default function SimulationStage({ simulation, sceneUnavailable, onSceneUnavailable }: SimulationStageProps) {
  const currentFrame = simulation.steps.find((item) => item.step_index === simulation.current_step);
  const activeDs = currentFrame?.data_structure_state ?? simulation.data_structure_state;
  const activeVars = currentFrame?.variables ?? simulation.variables;
  const activeState = currentFrame?.state ?? simulation.current_state;
  const state: Record<string, unknown> = { ...activeDs, ...activeVars, ...activeState };

  const viz = simulation.viz_type;

  // 1. Binary Search & Array Pointers (3D scene + fallback)
  if (viz === 'binary_search' || viz === 'array_pointers') {
    const arrayValues = asArray(activeDs.array ?? simulation.input.array);
    if (!arrayValues.length) return <EmptyStage />;
    if (sceneUnavailable) {
      return (
        <div className="simulation-fallback-array" role="list" aria-label="Array values">
          {arrayValues.map((value, index) => (
            <div
              key={`${index}-${String(value)}`}
              className={`fallback-cell ${Number(state.mid) === index ? 'current' : ''} ${state.found === true && Number(state.mid) === index ? 'found' : ''}`}
              role="listitem"
            >
              <strong>{String(value)}</strong>
              <span>{index}</span>
            </div>
          ))}
        </div>
      );
    }
    return (
      <Suspense fallback={<div className="scene-loading"><LoaderCircle className="spin" size={18} /> Preparing the scene…</div>}>
        <ArrayScene3D values={arrayValues} state={state} onUnavailable={onSceneUnavailable} />
      </Suspense>
    );
  }

  // 2. Sorting Algorithms (3D bars + 2D bar fallback)
  if (viz === 'sorting') {
    const values = asArray<number>(state.values ?? activeDs.values ?? simulation.input.array);
    if (!values.length) return <EmptyStage />;
    const comparing = asArray<number>(state.comparing);
    const sortedFrom = typeof state.sorted_from === 'number' ? state.sorted_from : values.length;
    if (!sceneUnavailable) {
      return (
        <Suspense fallback={<div className="scene-loading"><LoaderCircle className="spin" size={18} /> Preparing the scene…</div>}>
          <SortingScene3D values={values} comparing={comparing} sortedFrom={sortedFrom} onUnavailable={onSceneUnavailable} />
        </Suspense>
      );
    }
    const maxVal = Math.max(1, ...values.map((v) => Math.abs(Number(v)) || 1));
    return (
      <div className="graph-scene-wrap">
        <div className="sort-bars" role="list" aria-label="Sorting bars">
          {values.map((value, index) => {
            const height = Math.max(24, Math.round((Math.abs(Number(value)) / maxVal) * 120));
            const cls = comparing.includes(index) ? 'comparing' : index >= sortedFrom ? 'sorted' : '';
            return (
              <div className="sort-bar-wrap" role="listitem" key={`${index}-${value}`}>
                <div className={`sort-bar mono ${cls}`} style={{ height }}>{value}</div>
                <span>[{index}]</span>
              </div>
            );
          })}
        </div>
      </div>
    );
  }

  // 3. Graphs & Trees (all 12 full Graph topics + 4 Tree traversals)
  if (viz === 'graph_bfs' || viz === 'tree_dfs') {
    const nodes = asArray<GraphNodeCoord>(state.nodes);
    const edges = asArray<[string | number, string | number]>(state.edges);
    if (!nodes.length) return <EmptyStage />;

    const nodeMap = new Map(nodes.map((node) => [String(node.id), node]));
    const visited = asArray<string | number>(state.visited).map(String);
    const pending = asArray<string | number>(state.queue ?? state.stack ?? state.active_path).map(String);
    const currentId = state.current !== undefined && state.current !== null ? String(state.current) : null;
    const edgeWeights = asRecord(state.edge_weights);
    const distances = asRecord(state.distances);
    const inDegrees = asRecord(state.in_degrees);
    const components = asRecord(state.components);
    const mstEdges = asArray<[unknown, unknown, unknown]>(state.mst_edges).map(([u, v]) => `${String(u)}--${String(v)}`);
    const mstEdgeSet = new Set([...mstEdges, ...asArray<[unknown, unknown, unknown]>(state.mst_edges).map(([u, v]) => `${String(v)}--${String(u)}`)]);
    const cycleEdge = asArray<unknown>(state.cycle_edge);
    const cycleKey = cycleEdge.length >= 2 ? `${String(cycleEdge[0])}->${String(cycleEdge[1])}` : null;
    const matrix = asArray<Array<number | null>>(state.table ?? state.matrix);
    const isDirected = DIRECTED_GRAPH_ALGS.has(simulation.algorithm_id);
    const hasWeights = Object.keys(edgeWeights).length > 0;
    const hasDistances = Object.keys(distances).length > 0;
    const hasInDegrees = Object.keys(inDegrees).length > 0;
    const totalWeight = state.total_weight;
    const compCount = state.component_count ?? (typeof state.components === 'number' ? state.components : undefined);

    const matrixDescId = `graph-meta-${simulation.simulation_id}`;

    return (
      <div className="graph-scene-wrap">
        <div className="svg-stage graph-svg-stage">
          <svg
            viewBox="0 0 360 250"
            role="img"
            aria-label={`${simulation.algorithm_id.replaceAll('_', ' ')} graph execution trace`}
            aria-describedby={matrixDescId}
          >
            <title>{simulation.algorithm_id.replaceAll('_', ' ')} graph execution trace</title>
            <desc>
              {`Nodes: ${nodes.map((n) => n.id).join(', ')}. Visited: ${visited.join(', ') || 'none'}. Active queue or frontier: ${pending.join(', ') || 'empty'}.`}
            </desc>
            {isDirected && (
              <defs>
                <marker id="graph-arrow-muted" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
                  <path d="M 0 1 L 10 5 L 0 9 z" fill="#88978a" />
                </marker>
                <marker id="graph-arrow-active" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
                  <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--cyan)" />
                </marker>
                <marker id="graph-arrow-danger" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
                  <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--red)" />
                </marker>
              </defs>
            )}

            {edges.map(([rawU, rawV], index) => {
              const u = String(rawU);
              const v = String(rawV);
              const a = nodeMap.get(u);
              const b = nodeMap.get(v);
              if (!a || !b) return null;
              const dx = b.x - a.x;
              const dy = b.y - a.y;
              const dist = Math.hypot(dx, dy) || 1;
              const pad = 19;
              const x1 = a.x + (dx / dist) * pad;
              const y1 = a.y + (dy / dist) * pad;
              const x2 = b.x - (dx / dist) * pad;
              const y2 = b.y - (dy / dist) * pad;

              const isCycle = cycleKey === `${u}->${v}`;
              const isMst = mstEdgeSet.has(`${u}--${v}`);
              const isActive = isMst || (visited.includes(u) && (visited.includes(v) || pending.includes(v)));
              const stroke = isCycle ? 'var(--red)' : isMst ? 'var(--accent)' : isActive ? 'var(--cyan)' : '#69786b';
              const marker = isDirected
                ? (isCycle ? 'url(#graph-arrow-danger)' : isActive ? 'url(#graph-arrow-active)' : 'url(#graph-arrow-muted)')
                : undefined;

              const w = edgeWeights[`${u}->${v}`] ?? edgeWeights[`${v}->${u}`];
              const mx = (a.x + b.x) / 2;
              const my = (a.y + b.y) / 2;

              return (
                <g key={`${u}-${v}-${index}`}>
                  <line
                    x1={x1}
                    y1={y1}
                    x2={x2}
                    y2={y2}
                    stroke={stroke}
                    strokeWidth={isCycle || isMst ? 2.8 : isActive ? 2.2 : 1.5}
                    markerEnd={marker}
                  />
                  {hasWeights && w !== undefined && (
                    <g transform={`translate(${mx}, ${my})`}>
                      <rect x="-11" y="-8" width="22" height="16" rx="4" fill="#121713" stroke={isMst ? 'var(--accent)' : '#39463c'} strokeWidth="1" />
                      <text x="0" y="3.5" textAnchor="middle" fill={isMst ? 'var(--accent-bright)' : '#cfd8cf'} fontSize="9.5" fontWeight="600" className="mono">
                        {String(w)}
                      </text>
                    </g>
                  )}
                </g>
              );
            })}

            {nodes.map((node) => {
              const idStr = String(node.id);
              const isCurrent = currentId === idStr;
              const isVisited = visited.includes(idStr);
              const isPending = pending.includes(idStr);
              const fill = isCurrent ? 'var(--accent)' : isVisited ? 'var(--cyan)' : isPending ? '#3c321c' : '#212922';
              const textColor = isCurrent || isVisited ? '#101511' : 'var(--ink)';
              const stroke = isCurrent ? 'var(--accent-bright)' : isVisited ? 'var(--cyan)' : isPending ? 'var(--amber)' : '#4b5a4e';
              const dVal = distances[idStr];
              const degVal = inDegrees[idStr];
              const compVal = components[idStr];
              const badge = hasDistances && dVal !== undefined
                ? `d=${formatWeight(dVal)}`
                : hasInDegrees && degVal !== undefined
                  ? `in:${String(degVal)}`
                  : compVal !== undefined
                    ? `C${String(compVal)}`
                    : null;

              return (
                <g key={idStr}>
                  <circle cx={node.x} cy={node.y} r={isCurrent ? 20 : 17} fill={fill} stroke={stroke} strokeWidth={isCurrent ? 2.5 : 2} />
                  <text x={node.x} y={node.y + 4} textAnchor="middle" fill={textColor} fontSize="11.5" fontWeight="700" className="mono">
                    {idStr}
                  </text>
                  {badge && (
                    <g transform={`translate(${node.x}, ${node.y - 25})`}>
                      <rect x="-18" y="-8" width="36" height="14" rx="4" fill="#101511" stroke="#39463c" strokeWidth="1" />
                      <text x="0" y="2" textAnchor="middle" fill="var(--accent-bright)" fontSize="8.5" className="mono">
                        {badge}
                      </text>
                    </g>
                  )}
                </g>
              );
            })}
          </svg>

          <div id={matrixDescId} className="graph-meta-strip">
            <span>
              {viz === 'tree_dfs'
                ? 'Stack / Order'
                : simulation.algorithm_id === 'dijkstras_algorithm'
                  ? 'Frontier'
                  : simulation.algorithm_id === 'union_find'
                    ? 'Roots'
                    : 'Queue / Path'}
              : <strong>[{pending.join(', ') || 'empty'}]</strong>
            </span>
            <span>Visited: <strong>[{visited.join(' → ') || 'none'}]</strong></span>
            {typeof totalWeight === 'number' && <span>MST Weight: <strong>{totalWeight}</strong></span>}
            {typeof compCount === 'number' && <span>Components: <strong>{compCount}</strong></span>}
            {state.cycle_detected === true && <span className="graph-badge-warn">Cycle detected</span>}
            {state.negative_cycle === true && <span className="graph-badge-warn">Negative cycle detected</span>}
          </div>

          {matrix.length > 0 && (
            <div className="graph-matrix-wrap" role="region" aria-label="All-pairs distance matrix" tabIndex={0}>
              <table className="graph-matrix-table mono">
                <thead>
                  <tr>
                    <th scope="col">Node</th>
                    {nodes.map((col) => <th scope="col" key={String(col.id)}>{String(col.id)}</th>)}
                  </tr>
                </thead>
                <tbody>
                  {matrix.map((row, rIdx) => (
                    <tr key={rIdx}>
                      <th scope="row">{String(nodes[rIdx]?.id ?? rIdx)}</th>
                      {row.map((cell, cIdx) => (
                        <td key={cIdx} className={cell === null ? 'is-inf' : ''}>{formatWeight(cell)}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    );
  }

  // 4. Stack / Queue / Linked List / Call Stack / DP Tables
  if (viz === 'stack' || viz === 'queue' || viz === 'call_stack') {
    const items = asArray<unknown>(state.stack ?? state.queue ?? state.call_stack);
    const expression = typeof state.expression === 'string' ? state.expression : '';
    return (
      <div className="graph-scene-wrap">
        <div className="viz-stack-panel">
          {expression && <div className="viz-chip-strip mono">Input: <strong>{expression}</strong></div>}
          <div className="viz-chip-strip mono">
            {viz === 'queue' ? 'Front → Rear' : viz === 'call_stack' ? 'Call Stack' : 'Stack (bottom → top)'}:{' '}
            {items.length ? items.map((item, idx) => <span className="viz-chip" key={idx}>{String(item)}</span>) : <span className="viz-chip muted">empty</span>}
          </div>
        </div>
      </div>
    );
  }

  if (viz === 'linked_list') {
    const nodes = asArray<unknown>(state.nodes);
    const nextPtrs = asArray<number>(state.next_ptrs);
    if (!nodes.length) return <EmptyStage />;
    return (
      <div className="graph-scene-wrap">
        <div className="ll-chain" role="list" aria-label="Linked list nodes">
            {nodes.map((val, idx) => {
            const isCurr = state.curr_idx === idx;
            const isPrev = state.prev_idx === idx;
            const target = nextPtrs[idx];
            const arrow = target === undefined ? '→' : target === -1 ? '→ null' : `→ [${nodes[target]}]`;
            return (
              <div className="linked-entry" role="listitem" key={idx}>
                <div className={`fallback-cell ${isCurr ? 'current' : isPrev ? 'found' : ''}`}>
                  <strong>{String(val)}</strong>
                  <span>{isCurr ? 'curr' : isPrev ? 'prev' : idx}</span>
                </div>
                <span className="mono trace-position">{arrow}</span>
              </div>
            );
          })}
        </div>
      </div>
    );
  }

  if (viz === 'dp_table') {
    const dp = asArray<number | null>(state.dp);
    const activeIdx = typeof state.active_index === 'number' ? state.active_index : -1;
    const deps = asArray<number>(state.dependencies);
    if (!dp.length) return <EmptyStage />;
    return (
      <div className="graph-scene-wrap">
        <div className="simulation-fallback-array dp-fallback-row" role="list" aria-label="Dynamic programming values">
          {dp.map((val, idx) => (
            <div key={idx} role="listitem" className={`fallback-cell ${idx === activeIdx ? 'found' : deps.includes(idx) ? 'current' : ''}`}>
              <strong>{val === null ? '∞' : String(val)}</strong>
              <span>dp[{idx}]</span>
            </div>
          ))}
        </div>
      </div>
    );
  }

  if (viz === 'dp_2d_table') {
    const table = asArray<Array<number | null>>(state.table);
    if (!table.length) return <EmptyStage />;
    return (
      <div className="graph-scene-wrap">
        <div className="graph-matrix-wrap" role="region" aria-label="2D dynamic programming table" tabIndex={0}>
          <table className="graph-matrix-table mono">
            <tbody>
              {table.map((row, rIdx) => (
                <tr key={rIdx}>
                  {row.map((cell, cIdx) => (
                    <td key={cIdx}>{formatWeight(cell)}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    );
  }

  return <EmptyStage />;
}

function EmptyStage() {
  return (
    <div className="graph-scene-wrap">
      <div className="viz-empty">
        <Eye size={16} aria-hidden="true" />
        <span>Advance the trace to inspect step-by-step execution state.</span>
      </div>
    </div>
  );
}
