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
    }, 1500);
    return () => window.clearInterval(timer);
  }, [playing, spec.steps.length]);

  const currentStep = spec.steps[Math.min(stepIdx, Math.max(0, spec.steps.length - 1))];
  const state = currentStep?.state;
  const isFullTrace = spec.mode === 'full_solution_trace' && spec.steps.length > 1;

  return (
    <section className="card" aria-label="Binary Search Visualizer">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
        <h2 className="card-title" style={{ margin: 0 }}>
          <Eye size={18} aria-hidden="true" />
          {spec.title}
        </h2>
        <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
          <span className="target-chip mono">Target: {spec.target}</span>
          {spec.counts_as_hint && (
            <span className="pill pill-amber">Guided Hint View</span>
          )}
          {spec.mode === 'practice_overview' && (
            <span className="pill pill-primary">Spoiler-Free View</span>
          )}
          {spec.mode === 'full_solution_trace' && (
            <span className="pill pill-emerald">Full Execution Trace</span>
          )}
        </div>
      </div>

      <div className="viz-array-row" role="list" aria-label="Sorted array visualization">
        {spec.array.map((value, idx) => {
          const cellClass = state?.element_states?.[idx] ?? 'active';
          const isLow = state?.low === idx;
          const isMid = state?.mid === idx;
          const isHigh = state?.high === idx;

          return (
            <div
              key={`${idx}-${value}`}
              role="listitem"
              className={`viz-cell ${cellClass}`}
              aria-label={`Index ${idx}, value ${value}, state ${cellClass}`}
            >
              <div className="viz-val mono">{value}</div>
              <div className="viz-idx mono">idx {idx}</div>
              <div className="viz-pointers">
                {isLow && <span className="ptr-tag ptr-low">low</span>}
                {isMid && <span className="ptr-tag ptr-mid">mid</span>}
                {isHigh && <span className="ptr-tag ptr-high">high</span>}
              </div>
            </div>
          );
        })}
      </div>

      {currentStep && state && (
        <div className="viz-narration">
          <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 8, marginBottom: 4 }}>
            <strong>{currentStep.title}</strong>
            <span className="mono" style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
              {state.low !== null && state.high !== null
                ? `low=${state.low} | high=${state.high}${state.mid !== null ? ` | mid=${state.mid} (array[mid]=${state.mid_value})` : ''}`
                : 'Indices 0..8'}
              {state.inspected_count > 0 ? ` | Inspected: ${state.inspected_count}` : ''}
            </span>
          </div>
          <div>{currentStep.narration}</div>
        </div>
      )}

      {isFullTrace && (
        <div className="viz-controls">
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => { setPlaying(false); setStepIdx(0); }}
              disabled={stepIdx === 0}
              aria-label="Reset trace to first step"
            >
              <RotateCcw size={15} /> Reset
            </button>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => { setPlaying(false); setStepIdx((i) => Math.max(0, i - 1)); }}
              disabled={stepIdx === 0}
              aria-label="Previous iteration"
            >
              <SkipBack size={15} /> Prev
            </button>
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => {
                if (stepIdx >= spec.steps.length - 1) setStepIdx(0);
                setPlaying((p) => !p);
              }}
              aria-label={playing ? 'Pause animation' : 'Play animation'}
            >
              {playing ? <><Pause size={15} /> Pause</> : <><Play size={15} /> Play</>}
            </button>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => { setPlaying(false); setStepIdx((i) => Math.min(spec.steps.length - 1, i + 1)); }}
              disabled={stepIdx >= spec.steps.length - 1}
              aria-label="Next iteration"
            >
              Next <SkipForward size={15} />
            </button>
          </div>
          <span className="mono" style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
            Step {stepIdx + 1} of {spec.steps.length}
          </span>
        </div>
      )}
    </section>
  );
}
