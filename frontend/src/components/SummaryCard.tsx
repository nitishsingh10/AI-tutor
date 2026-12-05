import { Award, Compass, RefreshCw } from 'lucide-react';
import type { LearningSummary, UnderstandingLevel } from '../types';

interface SummaryCardProps {
  summary: LearningSummary;
  workedSolution: string | null;
  onStartNewRun: () => void;
  busy: boolean;
}

function levelLabel(level: UnderstandingLevel) {
  if (level === 'Demonstrated Understanding') return 'Demonstrated understanding';
  if (level === 'Developing') return 'Developing';
  return 'Getting started';
}

export function SummaryCard({ summary, workedSolution, onStartNewRun, busy }: SummaryCardProps) {
  return (
    <section className="panel summary-panel" aria-label="Understanding summary">
      <div className="panel-header summary-heading">
        <h2 className="panel-title"><Award size={16} /> Understanding summary</h2>
        <span className="badge badge-accent">{levelLabel(summary.understanding_level)}</span>
      </div>
      <div className="panel-body summary-body">
        <p>{summary.label_explanation}</p>
        {(summary.demonstrated_strengths.length > 0 || summary.missing_understanding.length > 0) && (
          <div className="summary-columns">
            {summary.demonstrated_strengths.length > 0 && <div><h3>What you demonstrated</h3><ul className="checklist">{summary.demonstrated_strengths.map((strength) => <li key={strength}>{strength}</li>)}</ul></div>}
            {summary.missing_understanding.length > 0 && <div><h3>What to revisit</h3><ul className="checklist">{summary.missing_understanding.map((item) => <li key={item}>{item}</li>)}</ul></div>}
          </div>
        )}
        {workedSolution && <div><h3>Worked solution</h3><pre className="solution-box mono">{workedSolution}</pre></div>}
        <div className="recommendation-box">
          <div className="recommendation-heading"><Compass size={14} /> Next step</div>
          <div>{summary.next_step_recommendation}</div>
        </div>
        <div className="summary-actions"><button type="button" className="button button-outline" onClick={onStartNewRun} disabled={busy}><RefreshCw size={14} /> Start a new run</button></div>
      </div>
    </section>
  );
}
