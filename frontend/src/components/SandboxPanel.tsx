import { useEffect, useState } from 'react';
import { Play, RotateCcw, ShieldCheck, Terminal } from 'lucide-react';
import { executeSandboxCode } from '../api';
import type { SandboxRunResult, SupportedLanguage } from '../types';

const STARTER_TEMPLATES: Record<SupportedLanguage, string> = {
  python: "def search(values, target):\n    # Write your approach here\n    return -1\n\nprint(search([2, 5, 8, 12, 16], 12))\n",
  javascript: "function search(values, target) {\n  // Write your approach here\n  return -1;\n}\n\nconsole.log(search([2, 5, 8, 12, 16], 12));\n",
  cpp: '#include <iostream>\n#include <vector>\nusing namespace std;\n\nint main() {\n    // Write your approach here\n    cout << "Try your solution" << endl;\n    return 0;\n}\n',
  java: 'public class Main {\n    public static void main(String[] args) {\n        // Write your approach here\n        System.out.println("Try your solution");\n    }\n}\n',
};

const LANGUAGES: Array<{ value: SupportedLanguage; label: string }> = [
  { value: 'python', label: 'Python 3' },
  { value: 'javascript', label: 'JavaScript' },
  { value: 'cpp', label: 'C++ 17' },
  { value: 'java', label: 'Java' },
];

interface SandboxPanelProps { moduleId: string; starterCode?: Record<string, string>; }

export function SandboxPanel({ moduleId, starterCode }: SandboxPanelProps) {
  const [language, setLanguage] = useState<SupportedLanguage>('python');
  const [code, setCode] = useState(starterCode?.python ?? STARTER_TEMPLATES.python);
  const [stdinText, setStdinText] = useState('');
  const [running, setRunning] = useState(false);
  const [result, setResult] = useState<SandboxRunResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setCode(starterCode?.[language] ?? STARTER_TEMPLATES[language]);
    setResult(null);
    setError(null);
  }, [moduleId, language, starterCode]);

  async function handleRun() {
    setRunning(true);
    setError(null);
    try {
      setResult(await executeSandboxCode(language, code, stdinText));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Code execution request failed.');
    } finally {
      setRunning(false);
    }
  }

  return (
    <section className="panel sandbox-panel" aria-label="Protected server code sandbox">
      <div className="panel-header">
        <h3 className="sandbox-heading"><Terminal size={16} aria-hidden="true" /> Code sandbox <span className="badge badge-cyan"><ShieldCheck size={11} aria-hidden="true" /> Server execution</span></h3>
        <div className="sandbox-actions">
          <label htmlFor="sandbox-lang-select" className="sandbox-lang-label">Language</label>
          <select id="sandbox-lang-select" value={language} onChange={(event) => setLanguage(event.target.value as SupportedLanguage)}>
            {LANGUAGES.map((item) => <option key={item.value} value={item.value}>{item.label}</option>)}
          </select>
          <button type="button" className="button button-quiet button-small" onClick={() => { setCode(starterCode?.[language] ?? STARTER_TEMPLATES[language]); setResult(null); setError(null); }}>
            <RotateCcw size={12} aria-hidden="true" /> Reset
          </button>
          <button type="button" className="button button-primary button-small" onClick={() => void handleRun()} disabled={running}>
            <Play size={12} aria-hidden="true" /> {running ? 'Running…' : 'Run code'}
          </button>
        </div>
      </div>
      <div className="panel-body sandbox-body">
        <label className="sr-only" htmlFor="challenge-sandbox-code">Sandbox code editor</label>
        <textarea id="challenge-sandbox-code" className="sandbox-editor" value={code} onChange={(event) => setCode(event.target.value)} spellCheck={false} />
        <label className="stdin-field" htmlFor="sandbox-stdin">Standard input (optional)<input id="sandbox-stdin" type="text" value={stdinText} onChange={(event) => setStdinText(event.target.value)} placeholder="Input passed to the program" /></label>
        {error && <div className="error-box" role="alert">{error}</div>}
        {result && (
          <div className="sandbox-output" role="region" aria-label="Sandbox execution output" tabIndex={0}>
            <div className="output-meta">
              <span>Status: <strong className={result.accepted ? 'output-success' : result.blocked_reason ? 'output-blocked' : 'output-error'}>{result.blocked_reason ? 'Blocked by safety checks' : result.timed_out ? 'Timed out' : result.accepted ? 'Success' : `Error · exit ${result.exit_code}`}</strong></span>
              <span>{result.execution_time_ms} ms</span>
            </div>
            {result.blocked_reason && <div className="output-blocked">{result.blocked_reason}</div>}
            {result.stdout && <div className="output-section"><span>stdout</span>{result.stdout}</div>}
            {result.stderr && <div className="output-section output-error"><span>stderr</span>{result.stderr}</div>}
            {!result.blocked_reason && !result.stdout && !result.stderr && <div>No output</div>}
          </div>
        )}
      </div>
    </section>
  );
}
