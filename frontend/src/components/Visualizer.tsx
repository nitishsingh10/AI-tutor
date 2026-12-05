import { lazy, Suspense, useEffect, useRef, useState } from 'react';
import { Expand, Eye, Pause, Play, RotateCcw, SkipBack, SkipForward } from 'lucide-react';
import type { VisualizationSpec } from '../types';

interface VisualizerProps { spec: VisualizationSpec; }
type TraceState = Record<string, any>;
const ArrayScene3D = lazy(() => import('./ArrayScene3D'));
const SortingScene3D = lazy(() => import('./SortingScene3D'));

export function Visualizer({ spec }: VisualizerProps) {
  const [stepIdx, setStepIdx] = useState(spec.active_step_index ?? 0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(1);
  const [flatView, setFlatView] = useState(false);
  const [webglAvailable, setWebglAvailable] = useState(true);
  const [fullscreen, setFullscreen] = useState(false);
  const sceneRef = useRef<HTMLElement | null>(null);

  useEffect(() => {
    setStepIdx(spec.active_step_index ?? 0);
    setPlaying(false);
  }, [spec]);

  useEffect(() => {
    if (!playing || spec.steps.length <= 1) return;
    const timer = window.setInterval(() => {
      setStepIdx((previous) => {
        if (previous >= spec.steps.length - 1) {
          setPlaying(false);
          return previous;
        }
        return previous + 1;
      });
    }, 1500 / speed);
    return () => window.clearInterval(timer);
  }, [playing, speed, spec.steps.length]);

  useEffect(() => {
    const updateFullscreen = () => setFullscreen(document.fullscreenElement === sceneRef.current);
    document.addEventListener('fullscreenchange', updateFullscreen);
    return () => document.removeEventListener('fullscreenchange', updateFullscreen);
  }, []);

  const boundedStep = Math.min(stepIdx, Math.max(0, spec.steps.length - 1));
  const currentStep = spec.steps[boundedStep];
  const state: TraceState = currentStep?.state ?? {};
  const hasFullTrace = spec.mode === 'full_solution_trace' && spec.steps.length > 1;
  const stateValues = getStateValues(spec, state);

  function renderStage() {
    if (spec.viz_type === 'binary_search' || spec.viz_type === 'array_pointers') {
      const values = spec.array ?? [];
      const states: string[] = state.element_states ?? values.map(() => 'active');
      if (!values.length) return <div className="viz-empty"><Eye size={18} /><span>No array values were supplied for this visualization.</span></div>;
      if (!flatView && webglAvailable) {
        return (
          <>
            <Suspense fallback={<div className="array-scene-loading"><span className="status-dot" /> Preparing the 3D trace</div>}>
              <ArrayScene3D values={values} state={state} onUnavailable={() => setWebglAvailable(false)} />
            </Suspense>
          </>
        );
      }
      return (
        <div className="viz-array-row" role="list" aria-label="Array execution trace">
          {values.map((value, index) => {
            const isLow = state.low === index || state.left === index || state.window_start === index;
            const isMid = state.mid === index;
            const isHigh = state.high === index || state.right === index || state.window_end === index;
            const cellState = states[index] ?? 'active';
            const isFound = cellState === 'found' || (state.found === true && isMid);
            const isDiscarded = cellState === 'discarded';
            const lowLabel = state.left !== undefined ? 'left' : state.window_start !== undefined ? 'start' : 'low';
            const highLabel = state.right !== undefined ? 'right' : state.window_end !== undefined ? 'end' : 'high';
            return (
              <div className={`viz-cell ${isFound ? 'found' : isMid ? 'mid' : isDiscarded ? 'discarded' : cellState}`} role="listitem" key={`${index}-${String(value)}`} aria-label={`Index ${index}, value ${String(value)}${isMid ? ', midpoint' : ''}${isFound ? ', found' : ''}`}>
                <div className="viz-val mono">{String(value)}</div>
                <div className="viz-idx mono">idx {index}</div>
                <div className="viz-pointers" aria-hidden="true">
                  {isLow && <span className="ptr-tag ptr-low">{lowLabel}</span>}
                  {isMid && <span className="ptr-tag ptr-mid">mid</span>}
                  {isHigh && <span className="ptr-tag ptr-high">{highLabel}</span>}
                </div>
              </div>
            );
          })}
        </div>
      );
    }

    if (spec.viz_type === 'sorting') {
      const values: number[] = state.values ?? spec.array ?? [];
      if (!values.length) return <EmptyScene />;
      const maxValue = Math.max(1, ...values);
      const comparing: number[] = state.comparing ?? [];
      const sortedFrom: number = state.sorted_from ?? values.length;
      if (!flatView && webglAvailable) {
        return <Suspense fallback={<div className="array-scene-loading"><span className="status-dot" /> Preparing the 3D trace</div>}><SortingScene3D values={values} comparing={comparing} sortedFrom={sortedFrom} onUnavailable={() => setWebglAvailable(false)} /></Suspense>;
      }
      return (
        <div className="sort-bars" role="list" aria-label="Sorting execution state">
          {values.map((value, index) => {
            const height = Math.max(22, Math.round((value / maxValue) * 106));
            const className = comparing.includes(index) ? 'comparing' : index >= sortedFrom ? 'sorted' : '';
            return (
              <div className="sort-bar-wrap" role="listitem" key={`${index}-${value}`} aria-label={`Index ${index}, value ${value}`}>
                <div className={`sort-bar mono ${className}`} style={{ height }}>{value}</div>
                <span>[{index}]</span>
              </div>
            );
          })}
        </div>
      );
    }

    if (spec.viz_type === 'stack') {
      const expression: string = state.expression ?? spec.metadata?.expression ?? '';
      const characterIndex: number = state.char_index ?? -1;
      const stack: string[] = state.stack ?? [];
      return (
        <div className="stack-layout">
          <div>
            <div className="viz-subheading">Input sequence</div>
            <div className="ll-chain" aria-label="Input sequence">
              {expression ? expression.split('').map((character, index) => (
                <div className={`viz-data-chip ${index === characterIndex ? 'is-active' : ''} ${index < characterIndex ? 'is-visited' : ''}`} key={`${character}-${index}`}>{character}<small className="viz-idx">{index}</small></div>
              )) : <EmptyScene />}
            </div>
          </div>
          <div>
            <div className="viz-subheading">Stack · top at the end</div>
            <div className="stack-tower" aria-label="Current stack">
              {stack.length ? stack.map((item, index) => <div className="stack-item" key={`${item}-${index}`}>{item}</div>) : <span className="stack-empty">Empty</span>}
            </div>
          </div>
        </div>
      );
    }

    if (spec.viz_type === 'linked_list') {
      const nodes: number[] = state.nodes ?? spec.array ?? [];
      const nextPointers: number[] = state.next_ptrs ?? [];
      if (!nodes.length) return <EmptyScene />;
      return (
        <div className="ll-chain" aria-label="Linked list execution trace">
          {nodes.map((value, index) => {
            const current = state.curr_idx === index;
            const previous = state.prev_idx === index;
            const nextTarget = nextPointers[index];
            const arrowLabel = nextTarget === undefined ? '→' : nextTarget === -1 ? '→ None' : nextTarget < index ? `← ${nodes[nextTarget]}` : `→ ${nodes[nextTarget]}`;
            return (
              <div className="linked-entry" key={`${index}-${value}`}>
                <div className="ll-node">
                  <div className={`ll-box mono ${current ? 'curr' : previous ? 'prev' : ''}`}>{value}</div>
                  <div className="viz-pointers">
                    {previous && <span className="ptr-tag ptr-low">prev</span>}
                    {current && <span className="ptr-tag ptr-mid">curr</span>}
                    {state.next_idx === index && <span className="ptr-tag ptr-high">next</span>}
                  </div>
                </div>
                <span className="mono viz-step-count">{arrowLabel}</span>
              </div>
            );
          })}
        </div>
      );
    }

    if (spec.viz_type === 'graph_bfs' || spec.viz_type === 'tree_dfs') {
      const nodes: Array<{ id: string | number; x: number; y: number }> = state.nodes ?? spec.metadata?.nodes ?? [];
      const edges: Array<[string | number, string | number]> = state.edges ?? spec.metadata?.edges ?? [];
      const byId = new Map(nodes.map((node) => [node.id, node]));
      const visited: Array<string | number> = state.visited ?? [];
      const pending: Array<string | number> = state.queue ?? state.stack ?? [];
      if (!nodes.length) return <EmptyScene />;
      return (
        <div className="svg-stage">
          <svg viewBox="0 0 360 245" role="img" aria-label={spec.viz_type === 'graph_bfs' ? 'Breadth-first graph trace' : 'Tree traversal trace'}>
            <title>{spec.viz_type === 'graph_bfs' ? 'Breadth-first graph trace' : 'Tree traversal trace'}</title>
            <desc>{`Queue or stack: ${pending.join(', ') || 'empty'}. Visited: ${visited.join(', ') || 'none'}.`}</desc>
            {edges.map(([from, to], index) => {
              const a = byId.get(from);
              const b = byId.get(to);
              if (!a || !b) return null;
              const isActive = visited.includes(from) && (visited.includes(to) || pending.includes(to));
              return <line key={index} x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke={isActive ? 'var(--cyan)' : 'var(--border-strong)'} strokeWidth={isActive ? 2.7 : 1.5} />;
            })}
            {nodes.map((node) => {
              const isCurrent = state.current === node.id;
              const isVisited = visited.includes(node.id);
              const isPending = pending.includes(node.id);
              const fill = isCurrent ? 'var(--accent)' : isVisited ? 'var(--cyan)' : isPending ? 'var(--amber-soft)' : 'var(--surface-raised)';
              const color = isCurrent ? 'var(--accent-ink)' : isVisited ? '#101611' : 'var(--ink)';
              const outline = isCurrent ? 'var(--accent)' : isVisited ? 'var(--cyan)' : isPending ? 'var(--amber)' : 'var(--border-strong)';
              return (
                <g key={String(node.id)}>
                  <circle cx={node.x} cy={node.y} r={isCurrent ? 21 : 18} fill={fill} stroke={outline} strokeWidth="2" />
                  <text x={node.x} y={node.y + 4} textAnchor="middle" fill={color} fontSize="12" fontWeight="600" className="mono">{String(node.id)}</text>
                </g>
              );
            })}
          </svg>
          <div className="viz-list-legend">
            <span>{spec.viz_type === 'graph_bfs' ? 'Queue' : 'Stack'}: [{pending.join(', ')}]</span>
            <span>Visited: [{visited.join(' → ')}]</span>
          </div>
        </div>
      );
    }

    if (spec.viz_type === 'dp_table') {
      const values: Array<number | null> = state.dp ?? [];
      const activeIndex: number | null = state.active_index ?? null;
      const dependencies: number[] = state.dependencies ?? [];
      return values.length ? (
        <div className="viz-array-row" role="list" aria-label="Dynamic programming state table">
          {values.map((value, index) => {
            const className = index === activeIndex ? 'found' : dependencies.includes(index) ? 'mid' : value !== null ? 'active' : 'discarded';
            return <div className={`viz-cell ${className}`} role="listitem" key={index}><div className="viz-val mono">{value === null ? '—' : value}</div><div className="viz-idx mono">dp[{index}]</div></div>;
          })}
        </div>
      ) : <EmptyScene />;
    }

    if (spec.steps.length) {
      return (
        <div className="viz-step-list" aria-label="Execution trace steps">
          {spec.steps.map((step, index) => <div className={`viz-step-row ${index === boundedStep ? 'is-current' : ''}`} key={step.step_index}><strong>{step.title}</strong><span>{step.state.state_summary ?? step.narration}</span></div>)}
        </div>
      );
    }
    return <EmptyScene />;
  }

  async function toggleFullscreen() {
    if (!sceneRef.current) return;
    try {
      if (document.fullscreenElement === sceneRef.current) await document.exitFullscreen();
      else await sceneRef.current.requestFullscreen();
    } catch {
      // Fullscreen can be unavailable in embedded browser contexts.
    }
  }

  return (
    <section ref={sceneRef} className={`panel visualizer-panel ${flatView ? 'is-flat' : ''}`} aria-label="Interactive algorithm visualizer">
      <div className="panel-header visualizer-header">
        <div className="visualizer-title-stack">
          <div className="panel-icon"><Eye size={15} aria-hidden="true" /></div>
          <div><h2>{spec.title}</h2><p>Scene follows the execution state returned for this lesson</p></div>
        </div>
        <div className="visualizer-state-badges">
          {spec.counts_as_hint && <span className="badge badge-cyan">Guided focus</span>}
          {spec.mode === 'practice_overview' && <span className="badge">Spoiler-safe view</span>}
          {spec.mode === 'full_solution_trace' && <span className="badge badge-accent">Full execution trace</span>}
          {(spec.viz_type === 'binary_search' || spec.viz_type === 'array_pointers' || spec.viz_type === 'sorting') && webglAvailable && (
            <button type="button" className="viz-flat-button" aria-pressed={flatView} aria-label={flatView ? 'Use the 3D scene' : 'Use the flat 2D scene'} onClick={() => setFlatView((value) => !value)}>{flatView ? '3D view' : '2D view'}</button>
          )}
          {(spec.viz_type === 'binary_search' || spec.viz_type === 'array_pointers' || spec.viz_type === 'sorting') && !webglAvailable && <span className="badge">2D fallback</span>}
          <button type="button" className="viz-flat-button" onClick={() => void toggleFullscreen()} aria-label={fullscreen ? 'Exit immersive view' : 'Open immersive view'}><Expand size={12} aria-hidden="true" /> {fullscreen ? 'Exit' : 'Expand'}</button>
        </div>
      </div>
      <div className="visualizer-body">
        <div className="viz-scene" role="group" aria-label="Trace visualization scene">
          {renderStage()}
        </div>

        {stateValues.length > 0 && (
          <div className="viz-readouts" aria-label="Current trace variables">
            {stateValues.map(([label, value]) => <div className="viz-readout" key={label}><span>{label}</span><strong>{value}</strong></div>)}
          </div>
        )}

        {currentStep && (
          <div className="viz-narration" aria-live="polite">
            <div><strong>{currentStep.title}</strong>{typeof state.iteration === 'number' && <span className="mono">iteration {state.iteration}</span>}</div>
            <div>{state.decision || currentStep.narration}</div>
          </div>
        )}
        {spec.mode === 'practice_overview' && !spec.counts_as_hint && (
          <div className="viz-narration practice-narration"><div><strong>Your turn</strong></div><div>The full trace stays hidden during practice. Try a step in your explanation or ask the tutor for guidance.</div></div>
        )}

        {hasFullTrace && (
          <>
            <input className="viz-scrubber" type="range" min={0} max={spec.steps.length - 1} value={boundedStep} aria-label="Execution trace position" onChange={(event) => { setPlaying(false); setStepIdx(Number(event.target.value)); }} />
            <div className="viz-controls">
              <div className="viz-control-group">
                <button type="button" className="button button-quiet button-small" onClick={() => { setPlaying(false); setStepIdx(0); }} disabled={boundedStep === 0} aria-label="Reset trace to first step"><RotateCcw size={12} aria-hidden="true" /> Reset</button>
                <button type="button" className="button button-quiet button-small" onClick={() => { setPlaying(false); setStepIdx((value) => Math.max(0, value - 1)); }} disabled={boundedStep === 0} aria-label="Previous iteration"><SkipBack size={12} aria-hidden="true" /> Prev</button>
                <button type="button" className="button button-primary button-small" onClick={() => { if (boundedStep === spec.steps.length - 1) setStepIdx(0); setPlaying((value) => !value); }} aria-label={playing ? 'Pause animation' : 'Play animation'}>{playing ? <><Pause size={12} aria-hidden="true" /> Pause</> : <><Play size={12} aria-hidden="true" /> Play trace</>}</button>
                <button type="button" className="button button-quiet button-small" onClick={() => { setPlaying(false); setStepIdx((value) => Math.min(spec.steps.length - 1, value + 1)); }} disabled={boundedStep >= spec.steps.length - 1} aria-label="Next iteration">Next <SkipForward size={12} aria-hidden="true" /></button>
                <span className="viz-step-count">Step {boundedStep + 1} of {spec.steps.length}</span>
              </div>
              <div className="viz-control-group">
                <select className="viz-speed" aria-label="Trace playback speed" value={speed} onChange={(event) => setSpeed(Number(event.target.value))}>
                  <option value={0.65}>0.65×</option><option value={1}>1×</option><option value={1.5}>1.5×</option>
                </select>
              </div>
            </div>
          </>
        )}
      </div>
    </section>
  );
}

function getStateValues(spec: VisualizationSpec, state: TraceState): Array<[string, string]> {
  const fields: Array<[string, unknown]> = [
    ['low', state.low],
    ['high', state.high],
    ['mid', state.mid],
    ['arr[mid]', state.mid_value],
    ['target', state.target ?? spec.target],
    ['inspected', state.inspected_count],
  ];
  return fields.filter(([, value]) => value !== undefined && value !== null).map(([label, value]) => [label, String(value)]);
}

function EmptyScene() {
  return <div className="viz-empty"><Eye size={18} aria-hidden="true" /><span>Scene data will appear when it’s supplied with the execution trace.</span></div>;
}
