import { BookOpen, Target } from 'lucide-react';
import type { PublicProblem } from '../types';

interface ProblemPanelProps { problem: PublicProblem; }

export function ProblemPanel({ problem }: ProblemPanelProps) {
  return (
    <section className="panel problem-panel" aria-label="Concept card and practice problem">
      <div className="panel-header">
        <h2 className="panel-title problem-title-group"><BookOpen size={15} aria-hidden="true" /> Concept card</h2>
        <div className="problem-badges">
          {problem.category && <span className="badge badge-cyan">{problem.category}</span>}
          {problem.difficulty && <span className="badge">{problem.difficulty}</span>}
        </div>
      </div>
      <div className="panel-body">
        <div className="objective-callout"><strong>Learning objective</strong><br />{problem.learning_objective}</div>
        <div className="problem-subhead">
          <h3><Target size={14} aria-hidden="true" /> Practice challenge</h3>
          {problem.target !== null && problem.target !== undefined && <span className="target-value">target · {String(problem.target)}</span>}
        </div>
        <p className="problem-prompt">{problem.prompt}</p>
        {problem.array?.length > 0 && (
          <div className="problem-array" role="list" aria-label="Problem input array">
            {problem.array.map((value, index) => (
              <div className="problem-cell" role="listitem" key={`${index}-${String(value)}`}><strong>{String(value)}</strong><span>idx {index}</span></div>
            ))}
          </div>
        )}
        {problem.requirements.length > 0 && <>
          <h3 className="problem-list-heading">In your explanation</h3>
          <ol className="checklist">{problem.requirements.map((requirement) => <li key={requirement}>{requirement}</li>)}</ol>
        </>}
        {(problem.core_rules.length > 0 || problem.important_points.length > 0) && (
          <details className="problem-details">
            <summary>Algorithm notes</summary>
            <div className="problem-details-body">
              {problem.core_rules.length > 0 && <><h3>Core rules</h3><ul className="checklist">{problem.core_rules.map((rule) => <li key={rule}><code>{rule}</code></li>)}</ul></>}
              {problem.important_points.length > 0 && <><h3>Important points</h3><ul className="checklist">{problem.important_points.map((point) => <li key={point}>{point}</li>)}</ul></>}
            </div>
          </details>
        )}
      </div>
    </section>
  );
}
