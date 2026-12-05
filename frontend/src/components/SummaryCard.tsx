import { Award, Compass, RefreshCw } from 'lucide-react';
import type { LearningSummary, UnderstandingLevel } from '../types';

interface SummaryCardProps {
  summary: LearningSummary;
  workedSolution: string | null;
  onStartNewRun: () => void;
  busy: boolean;
}

function labelClass(level: UnderstandingLevel): string {
  if (level === 'Demonstrated Understanding') return 'gh-label gh-label-green';
  if (level === 'Developing') return 'gh-label gh-label-blue';
  return 'gh-label gh-label-amber';
}

export function SummaryCard({ summary, workedSolution, onStartNewRun, busy }: SummaryCardProps) {
  return (
    <section className="gh-box" aria-label="Understanding Summary" style={{ borderColor: 'var(--gh-success-fg)' }}>
      <div className="gh-box-header" style={{ background: 'var(--gh-success-subtle)' }}>
        <h2 className="gh-box-title">
          <Award size={16} aria-hidden="true" />
          Understanding Summary
        </h2>
        <span className={labelClass(summary.understanding_level)}>
          Understanding Level: {summary.understanding_level}
        </span>
      </div>

      <div className="gh-box-body">
        <p style={{ margin: '0 0 10px' }}>{summary.label_explanation}</p>

        {summary.demonstrated_strengths.length > 0 && (
          <div style={{ marginBottom: 10 }}>
            <strong>Demonstrated Strengths</strong>
            <ul className="checklist">
              {summary.demonstrated_strengths.map((s) => (
                <li key={s}>{s}</li>
              ))}
            </ul>
          </div>
        )}

        {summary.missing_understanding.length > 0 && (
          <div style={{ marginBottom: 10 }}>
            <strong>Areas to Strengthen</strong>
            <ul className="checklist">
              {summary.missing_understanding.map((m) => (
                <li key={m}>{m}</li>
              ))}
            </ul>
          </div>
        )}

        {workedSolution && (
          <div>
            <strong>Worked Reference Solution</strong>
            <pre className="solution-box mono">{workedSolution}</pre>
          </div>
        )}

        <div className="recommendation-box">
          <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontWeight: 600, marginBottom: 2 }}>
            <Compass size={15} aria-hidden="true" /> Personalised Next Step
          </div>
          <div>{summary.next_step_recommendation}</div>
        </div>

        <div style={{ marginTop: 14 }}>
          <button type="button" className="btn btn-primary" onClick={onStartNewRun} disabled={busy}>
            <RefreshCw size={14} /> Start New Run
          </button>
        </div>
      </div>
    </section>
  );
}
