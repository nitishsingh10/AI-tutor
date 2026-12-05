import { BookOpen, Target } from 'lucide-react';
import type { PublicProblem } from '../types';

interface ProblemPanelProps {
  problem: PublicProblem;
}

export function ProblemPanel({ problem }: ProblemPanelProps) {
  return (
    <aside className="gh-box" aria-label="Concept Card and Practice Problem">
      <div className="gh-box-header">
        <h2 className="gh-box-title">
          <BookOpen size={16} aria-hidden="true" />
          Concept Card — {problem.title}
        </h2>
        <div style={{ display: 'flex', gap: 6 }}>
          {problem.category && <span className="gh-label">{problem.category}</span>}
          {problem.difficulty && <span className="gh-label gh-label-blue">{problem.difficulty}</span>}
        </div>
      </div>

      <div className="gh-box-body">
        <div className="objective-callout">
          <strong>Learning Objective:</strong> {problem.learning_objective}
        </div>

        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8, marginBottom: 8 }}>
          <strong style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
            <Target size={15} aria-hidden="true" /> Practice Problem
          </strong>
          {problem.target !== null && problem.target !== undefined && (
            <span className="gh-label gh-label-purple mono">Target: {String(problem.target)}</span>
          )}
        </div>

        <p style={{ margin: '0 0 10px', fontSize: 13 }}>{problem.prompt}</p>

        {problem.array && problem.array.length > 0 && (
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 5, marginBottom: 12 }}>
            {problem.array.map((val, idx) => (
              <div
                key={`${idx}-${val}`}
                style={{
                  padding: '4px 8px',
                  borderRadius: 6,
                  border: '1px solid var(--gh-border-default)',
                  background: 'var(--gh-canvas-subtle)',
                  textAlign: 'center',
                }}
              >
                <div className="mono" style={{ fontWeight: 700, fontSize: 13 }}>{String(val)}</div>
                <div className="mono" style={{ fontSize: 10, color: 'var(--gh-fg-muted)' }}>[{idx}]</div>
              </div>
            ))}
          </div>
        )}

        <strong style={{ fontSize: 13 }}>Your explanation should cover:</strong>
        <ol className="checklist">
          {problem.requirements.map((req) => (
            <li key={req}>{req}</li>
          ))}
        </ol>

        <details style={{ marginTop: 14, borderTop: '1px solid var(--gh-border-muted)', paddingTop: 10 }}>
          <summary style={{ cursor: 'pointer', fontWeight: 600, fontSize: 13, color: 'var(--gh-accent-fg)' }}>
            Algorithm Rules & Reference Notes
          </summary>
          <div style={{ marginTop: 8, fontSize: 12.5, color: 'var(--gh-fg-muted)' }}>
            <strong style={{ color: 'var(--gh-fg-default)' }}>Core Rules</strong>
            <ul className="checklist" style={{ marginBottom: 8 }}>
              {problem.core_rules.map((r) => (
                <li key={r}><code>{r}</code></li>
              ))}
            </ul>
            <strong style={{ color: 'var(--gh-fg-default)' }}>Important Points</strong>
            <ul className="checklist">
              {problem.important_points.map((pt) => (
                <li key={pt}>{pt}</li>
              ))}
            </ul>
          </div>
        </details>
      </div>
    </aside>
  );
}
