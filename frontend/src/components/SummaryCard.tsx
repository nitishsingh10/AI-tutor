import { Award, Compass, RefreshCw } from 'lucide-react';
import type { LearningSummary, UnderstandingLevel } from '../types';

interface SummaryCardProps {
  summary: LearningSummary;
  workedSolution: string | null;
  onStartNewRun: () => void;
  busy: boolean;
}

function getLabelStyle(level: UnderstandingLevel): string {
  if (level === 'Demonstrated Understanding') return 'label-demonstrated';
  if (level === 'Developing') return 'label-developing';
  return 'label-getting-started';
}

export function SummaryCard({ summary, workedSolution, onStartNewRun, busy }: SummaryCardProps) {
  return (
    <section className="card summary-card" aria-label="Understanding Summary">
      <h2 className="card-title">
        <Award size={19} aria-hidden="true" />
        Understanding Summary
      </h2>

      <div className={`label-banner ${getLabelStyle(summary.understanding_level)}`}>
        Understanding Level: {summary.understanding_level}
      </div>

      <p style={{ margin: '0 0 12px', fontSize: '0.92rem' }}>{summary.label_explanation}</p>

      {summary.demonstrated_strengths.length > 0 && (
        <div style={{ marginBottom: 10 }}>
          <strong style={{ fontSize: '0.86rem' }}>Demonstrated Strengths</strong>
          <ul className="checklist" style={{ marginTop: 4 }}>
            {summary.demonstrated_strengths.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
      )}

      {summary.missing_understanding.length > 0 && (
        <div style={{ marginBottom: 10 }}>
          <strong style={{ fontSize: '0.86rem' }}>Areas to Strengthen</strong>
          <ul className="checklist" style={{ marginTop: 4 }}>
            {summary.missing_understanding.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
      )}

      {workedSolution && (
        <div>
          <strong style={{ fontSize: '0.86rem' }}>Worked Reference Solution</strong>
          <pre className="solution-box mono">{workedSolution}</pre>
        </div>
      )}

      <div className="recommendation-box">
        <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontWeight: 700, marginBottom: 4 }}>
          <Compass size={16} aria-hidden="true" />
          Personalised Next Step
        </div>
        <div style={{ fontSize: '0.9rem' }}>{summary.next_step_recommendation}</div>
      </div>

      <div style={{ marginTop: 16 }}>
        <button
          type="button"
          className="btn btn-primary"
          onClick={onStartNewRun}
          disabled={busy}
        >
          <RefreshCw size={15} /> Start New Run
        </button>
      </div>
    </section>
  );
}
