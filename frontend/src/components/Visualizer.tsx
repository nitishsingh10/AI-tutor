import { useEffect, useState } from 'react';
import { Eye, Pause, Play, RotateCcw, SkipBack, SkipForward } from 'lucide-react';
import type { VisualizationSpec } from '../types';

interface VisualizerProps {
  spec: VisualizationSpec;
}

export function Visualizer({ spec }: VisualizerProps) {
  const [stepIdx, setStepIdx] = useState(0);
  const [playing, setPlaying] = useState(false);

  useEffect(() => {
    setStepIdx(spec.active_step_index ?? 0);
    setPlaying(false);
  }, [spec]);

  useEffect(() => {
    if (!playing || spec.steps.length <= 1) return;
    const timer = window.setInterval(() => {
      setStepIdx((prev) => {
        if (prev >= spec.steps.length - 1) {
          setPlaying(false);
          return prev;
        }
        return prev + 1;
      });
    }, 1350);
    return () => window.clearInterval(timer);
  }, [playing, spec.steps.length]);

  const currentStep = spec.steps[Math.min(stepIdx, Math.max(0, spec.steps.length - 1))];
  const state = currentStep?.state ?? {};
  const isFullTrace = spec.mode === 'full_solution_trace' && spec.steps.length > 1;

  function renderStage() {
    if (spec.viz_type === 'binary_search' || spec.viz_type === 'array_pointers') {
      const states: string[] = state.element_states ?? spec.array.map(() => 'active');
      return (
        <div className="viz-array-row" role="list" aria-label="Array pointer visualization">
          {spec.array.map((value, idx) => {
            const cellClass = states[idx] ?? 'active';
            const isLow = state.low === idx || state.left === idx || state.window_start === idx;
            const isMid = state.mid === idx;
            const isHigh = state.high === idx || state.right === idx || state.window_end === idx;
            const lowTag = state.left !== undefined ? 'left' : state.window_start !== undefined ? 'start' : 'low';
            const highTag = state.right !== undefined ? 'right' : state.window_end !== undefined ? 'end' : 'high';

            return (
              <div key={`${idx}-${value}`} role="listitem" className={`viz-cell ${cellClass}`}>
                <div className="viz-val mono">{value}</div>
                <div className="viz-idx mono">idx {idx}</div>
                <div className="viz-pointers">
                  {isLow && <span className="ptr-tag ptr-low">{lowTag}</span>}
                  {isMid && <span className="ptr-tag ptr-mid">mid</span>}
                  {isHigh && <span className="ptr-tag ptr-high">{highTag}</span>}
                </div>
              </div>
            );
          })}
        </div>
      );
    }

    if (spec.viz_type === 'sorting') {
      const vals: number[] = state.values ?? spec.array ?? [];
      const maxVal = Math.max(1, ...vals);
      const comparing: number[] = state.comparing ?? [];
      const sortedFrom: number = state.sorted_from ?? vals.length;

      return (
        <div className="sort-bars" aria-label="Sorting bar animation">
          {vals.map((val, idx) => {
            const pct = Math.max(22, Math.round((val / maxVal) * 128));
            const cls = comparing.includes(idx)
              ? 'comparing'
              : idx >= sortedFrom
                ? 'sorted'
                : '';
            return (
              <div key={idx} className="sort-bar-wrap">
                <div className={`sort-bar mono ${cls}`} style={{ height: `${pct}px` }}>
                  {val}
                </div>
                <span className="mono" style={{ fontSize: 11, color: 'var(--gh-fg-muted)' }}>
                  [{idx}]
                </span>
              </div>
            );
          })}
        </div>
      );
    }

    if (spec.viz_type === 'stack') {
      const expr: string = state.expression ?? spec.metadata?.expression ?? '{[()]}';
      const charIdx: number = state.char_index ?? -1;
      const stack: string[] = state.stack ?? [];
      return (
        <div className="stack-layout">
          <div>
            <div style={{ fontSize: 12, fontWeight: 600, marginBottom: 6, color: 'var(--gh-fg-muted)' }}>
              Input Tape
            </div>
            <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
              {expr.split('').map((ch, idx) => (
                <div
                  key={idx}
                  className={`viz-cell ${idx === charIdx ? 'pointer' : idx < charIdx ? 'discarded' : 'active'}`}
                  style={{ minWidth: 40, padding: '8px 6px' }}
                >
                  <div className="viz-val mono">{ch}</div>
                  <div className="viz-idx mono">{idx}</div>
                </div>
              ))}
            </div>
          </div>
          <div>
            <div style={{ fontSize: 12, fontWeight: 600, marginBottom: 6, color: 'var(--gh-fg-muted)' }}>
              LIFO Stack (Top ↑)
            </div>
            <div className="stack-tower" aria-label="Stack contents">
              {stack.length === 0 ? (
                <span className="mono" style={{ fontSize: 12, color: 'var(--gh-fg-muted)', textAlign: 'center' }}>
                  (empty)
                </span>
              ) : (
                stack.map((item, idx) => (
                  <div key={`${idx}-${item}`} className="stack-item mono">
                    {item}
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      );
    }

    if (spec.viz_type === 'linked_list') {
      const nodes: number[] = state.nodes ?? spec.array ?? [];
      const nextPtrs: number[] = state.next_ptrs ?? [];
      return (
        <div className="ll-chain" aria-label="Linked list pointer visualization">
          {nodes.map((val, idx) => {
            const isCurr = state.curr_idx === idx;
            const isPrev = state.prev_idx === idx;
            const targetIdx = nextPtrs[idx];
            const arrowText =
              targetIdx === undefined
                ? '→'
                : targetIdx === -1
                  ? '→ None'
                  : targetIdx < idx
                    ? `← (${nodes[targetIdx]})`
                    : `→ (${nodes[targetIdx]})`;

            return (
              <div key={idx} style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <div className="ll-node">
                  <div className={`ll-box mono ${isCurr ? 'curr' : isPrev ? 'prev' : ''}`}>
                    {val}
                  </div>
                  <div className="viz-pointers">
                    {isPrev && <span className="ptr-tag ptr-low">prev</span>}
                    {isCurr && <span className="ptr-tag ptr-mid">curr</span>}
                    {state.next_idx === idx && <span className="ptr-tag ptr-high">next</span>}
                  </div>
                </div>
                <span className="mono" style={{ fontSize: 12, color: 'var(--gh-fg-muted)' }}>
                  {arrowText}
                </span>
              </div>
            );
          })}
        </div>
      );
    }

    if (spec.viz_type === 'graph_bfs' || spec.viz_type === 'tree_dfs') {
      const nodes: Array<{ id: string | number; x: number; y: number }> = state.nodes ?? spec.metadata?.nodes ?? [];
      const edges: Array<[string | number, string | number]> = state.edges ?? spec.metadata?.edges ?? [];
      const byId = new Map(nodes.map((n) => [n.id, n]));
      const visited: Array<string | number> = state.visited ?? [];
      const queueOrStack: Array<string | number> = state.queue ?? state.stack ?? [];
      const current = state.current;

      return (
        <div className="svg-stage">
          <svg width="360" height="245" viewBox="0 0 360 245" role="img" aria-label="Graph or Tree traversal animation">
            {edges.map(([u, v], idx) => {
              const a = byId.get(u);
              const b = byId.get(v);
              if (!a || !b) return null;
              const activeEdge = visited.includes(u) && (visited.includes(v) || queueOrStack.includes(v));
              return (
                <line
                  key={idx}
                  x1={a.x}
                  y1={a.y}
                  x2={b.x}
                  y2={b.y}
                  stroke={activeEdge ? '#0969da' : '#d0d7de'}
                  strokeWidth={activeEdge ? 2.5 : 1.7}
                  style={{ transition: 'stroke 0.25s ease' }}
                />
              );
            })}
            {nodes.map((n) => {
              const isCurr = current === n.id;
              const isVisited = visited.includes(n.id);
              const isQueued = queueOrStack.includes(n.id);
              const fill = isCurr
                ? '#0969da'
                : isVisited
                  ? '#1a7f37'
                  : isQueued
                    ? '#fff8c5'
                    : '#ffffff';
              const stroke = isCurr
                ? '#0550ae'
                : isVisited
                  ? '#116329'
                  : isQueued
                    ? '#9a6700'
                    : '#8c959f';
              const textColor = isCurr || isVisited ? '#ffffff' : '#1f2328';
              return (
                <g key={String(n.id)}>
                  <circle
                    cx={n.x}
                    cy={n.y}
                    r={isCurr ? 22 : 19}
                    fill={fill}
                    stroke={stroke}
                    strokeWidth={2.5}
                    style={{ transition: 'all 0.25s ease' }}
                  />
                  <text
                    x={n.x}
                    y={n.y + 4}
                    textAnchor="middle"
                    fill={textColor}
                    fontSize="13"
                    fontWeight="700"
                    className="mono"
                  >
                    {String(n.id)}
                  </text>
                </g>
              );
            })}
          </svg>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, fontSize: 12 }}>
            <span className="gh-label gh-label-blue mono">
              {spec.viz_type === 'graph_bfs' ? 'Queue' : 'Stack'}: [{queueOrStack.join(', ')}]
            </span>
            <span className="gh-label gh-label-green mono">
              Visited: [{visited.join(' → ')}]
            </span>
          </div>
        </div>
      );
    }

    if (spec.viz_type === 'dp_table') {
      const dp: Array<number | null> = state.dp ?? [];
      const activeIdx: number | null = state.active_index ?? null;
      const deps: number[] = state.dependencies ?? [];
      return (
        <div className="viz-array-row" aria-label="Dynamic programming table">
          {dp.map((val, idx) => {
            const cls =
              idx === activeIdx
                ? 'found'
                : deps.includes(idx)
                  ? 'pointer'
                  : val !== null
                    ? 'active'
                    : 'discarded';
            return (
              <div key={idx} className={`viz-cell ${cls}`}>
                <div className="viz-val mono">{val === null ? '—' : val}</div>
                <div className="viz-idx mono">dp[{idx}]</div>
              </div>
            );
          })}
        </div>
      );
    }

    // Universal timeline_trace animation for any Custom DSA question
    return (
      <div style={{ display: 'flex', flexDirection: 'column', gap: 8, margin: '10px 0' }}>
        {spec.steps.map((s, idx) => {
          const isActive = idx === stepIdx;
          return (
            <div
              key={idx}
              style={{
                padding: '10px 12px',
                borderRadius: 6,
                border: isActive ? '1.5px solid var(--gh-accent-fg)' : '1px solid var(--gh-border-muted)',
                background: isActive ? 'var(--gh-accent-subtle)' : 'var(--gh-canvas-subtle)',
                transition: 'all 0.25s ease',
              }}
            >
              <div style={{ fontWeight: 600, fontSize: 13 }}>{s.title}</div>
              <div className="mono" style={{ fontSize: 12, color: 'var(--gh-fg-muted)' }}>
                {s.state?.state_summary ?? s.narration}
              </div>
            </div>
          );
        })}
      </div>
    );
  }

  return (
    <section className="gh-box" aria-label="Interactive Algorithm Visualizer">
      <div className="gh-box-header">
        <h2 className="gh-box-title">
          <Eye size={16} aria-hidden="true" />
          {spec.title}
        </h2>
        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', alignItems: 'center' }}>
          {spec.target !== null && spec.target !== undefined && (
            <span className="gh-label gh-label-purple mono">Target: {String(spec.target)}</span>
          )}
          {spec.counts_as_hint && <span className="gh-label gh-label-amber">Guided Hint View</span>}
          {spec.mode === 'practice_overview' && <span className="gh-label gh-label-blue">Spoiler-Free View</span>}
          {spec.mode === 'full_solution_trace' && <span className="gh-label gh-label-green">Full Execution Trace</span>}
        </div>
      </div>

      <div className="gh-box-body">
        {renderStage()}

        {currentStep && (
          <div className="viz-narration">
            <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 8, marginBottom: 3 }}>
              <strong>{currentStep.title}</strong>
              {spec.viz_type === 'binary_search' && state.low !== null && state.high !== null && (
                <span className="mono" style={{ fontSize: 12, color: 'var(--gh-fg-muted)' }}>
                  low={state.low} | high={state.high}
                  {state.mid !== null ? ` | mid=${state.mid} (array[mid]=${state.mid_value})` : ''}
                  {state.inspected_count > 0 ? ` | Inspected: ${state.inspected_count}` : ''}
                </span>
              )}
            </div>
            <div>{state.decision || currentStep.narration}</div>
          </div>
        )}

        {isFullTrace && (
          <div className="viz-controls">
            <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
              <button
                type="button"
                className="btn"
                onClick={() => { setPlaying(false); setStepIdx(0); }}
                disabled={stepIdx === 0}
                aria-label="Reset trace to first step"
              >
                <RotateCcw size={14} /> Reset
              </button>
              <button
                type="button"
                className="btn"
                onClick={() => { setPlaying(false); setStepIdx((i) => Math.max(0, i - 1)); }}
                disabled={stepIdx === 0}
                aria-label="Previous iteration"
              >
                <SkipBack size={14} /> Prev
              </button>
              <button
                type="button"
                className="btn btn-blue"
                onClick={() => {
                  if (stepIdx >= spec.steps.length - 1) setStepIdx(0);
                  setPlaying((p) => !p);
                }}
                aria-label={playing ? 'Pause animation' : 'Play animation'}
              >
                {playing ? <><Pause size={14} /> Pause</> : <><Play size={14} /> Animate</>}
              </button>
              <button
                type="button"
                className="btn"
                onClick={() => { setPlaying(false); setStepIdx((i) => Math.min(spec.steps.length - 1, i + 1)); }}
                disabled={stepIdx >= spec.steps.length - 1}
                aria-label="Next iteration"
              >
                Next <SkipForward size={14} />
              </button>
            </div>
            <span className="mono" style={{ fontSize: 12, color: 'var(--gh-fg-muted)' }}>
              Step {stepIdx + 1} of {spec.steps.length}
            </span>
          </div>
        )}
      </div>
    </section>
  );
}
