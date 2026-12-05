import { Award, Compass, RefreshCw } from 'lucide-react';
import type { LearningSummary, UnderstandingLevel } from '../types';

interface SummaryCardProps {
  summary: LearningSummary;
  workedSolution: string | null;
  onStartNewRun: () => void;
  busy: boolean;
}

function levelLabel(level: UnderstandingLevel) {
  return level;
}

export function SummaryCard({ summary, workedSolution, onStartNewRun, busy }: SummaryCardProps) {
  return (
    <section className="panel summary-panel" aria-label="Understanding summary">
      <div className="panel-header summary-heading">
        <h3 className="panel-title"><Award size={16} aria-hidden="true" /> Understanding summary</h3>
        <span className="badge badge-accent">{levelLabel(summary.understanding_level)}</span>
      </div>
      <div className="panel-body summary-body">
        <p>{summary.label_explanation}</p>
        {(summary.demonstrated_strengths.length > 0 || summary.missing_understanding.length > 0) && (
          <div className="summary-columns">
            {summary.demonstrated_strengths.length > 0 && <div><h4>What you demonstrated</h4><ul className="checklist">{summary.demonstrated_strengths.map((strength) => <li key={strength}>{strength}</li>)}</ul></div>}
            {summary.missing_understanding.length > 0 && <div><h4>What to revisit</h4><ul className="checklist">{summary.missing_understanding.map((item) => <li key={item}>{item}</li>)}</ul></div>}
          </div>
        )}
        {workedSolution && <div><h4>Worked solution</h4><pre className="solution-box mono" tabIndex={0} aria-label="Worked solution">{workedSolution}</pre></div>}
        <div className="recommendation-box">
          <div className="recommendation-heading"><Compass size={14} aria-hidden="true" /> Next step</div>
          <div>{summary.next_step_recommendation}</div>
        </div>
        <div className="summary-actions"><button type="button" className="button button-outline" onClick={onStartNewRun} disabled={busy}><RefreshCw size={14} aria-hidden="true" /> Start New Run</button></div>
      </div>
    </section>
  );
}
