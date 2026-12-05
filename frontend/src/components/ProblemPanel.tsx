import { BookOpen, Target } from 'lucide-react';
import type { PublicProblem } from '../types';

interface ProblemPanelProps {
  problem: PublicProblem;
}

export function ProblemPanel({ problem }: ProblemPanelProps) {
  return (
    <aside className="card" aria-label="Concept Card and Practice Problem">
      <h2 className="card-title">
        <BookOpen size={18} aria-hidden="true" />
        Concept Card — {problem.title}
      </h2>

      <div className="objective-box">
        <strong>Learning Objective:</strong> {problem.learning_objective}
      </div>

      <div style={{ marginTop: 16 }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8, flexWrap: 'wrap' }}>
          <h3 style={{ margin: 0, fontSize: '0.95rem', display: 'flex', alignItems: 'center', gap: 6 }}>
            <Target size={16} aria-hidden="true" />
            Practice Problem
          </h3>
          <span className="target-chip mono">Target: {problem.target}</span>
        </div>

        <div className="mini-array" aria-label="Practice problem sorted array">
          {problem.array.map((val, idx) => (
            <div key={`${idx}-${val}`} className="mini-cell">
              <span className="mini-cell-val mono">{val}</span>
              <span className="mini-cell-idx mono">[{idx}]</span>
            </div>
          ))}
        </div>

        <p style={{ margin: '0 0 8px', fontSize: '0.9rem', fontWeight: 600 }}>
          Explain how Binary Search locates target {problem.target}. Include:
        </p>
        <ol className="checklist">
          {problem.requirements.map((req) => (
            <li key={req}>{req}</li>
          ))}
        </ol>
      </div>

      <details className="details-toggle">
        <summary>Concept Card Reference Rules & Notes</summary>
        <div style={{ marginTop: 10, fontSize: '0.85rem', color: 'var(--text-muted)' }}>
          <p style={{ margin: '0 0 6px', fontWeight: 600, color: 'var(--text)' }}>Algorithm Rules</p>
          <ul className="checklist" style={{ marginBottom: 10 }}>
            {problem.core_rules.map((rule) => (
              <li key={rule}>
                <code>{rule}</code>
              </li>
            ))}
          </ul>
          <p style={{ margin: '0 0 6px', fontWeight: 600, color: 'var(--text)' }}>Important Points</p>
          <ul className="checklist">
            {problem.important_points.map((pt) => (
              <li key={pt}>{pt}</li>
            ))}
          </ul>
        </div>
      </details>
    </aside>
  );
}
