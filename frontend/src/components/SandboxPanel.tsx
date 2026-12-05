import { useEffect, useState } from 'react';
import { Play, RotateCcw, ShieldCheck, Terminal } from 'lucide-react';
import { executeSandboxCode } from '../api';
import type { SandboxRunResult, SupportedLanguage } from '../types';

const FALLBACK_TEMPLATES: Record<SupportedLanguage, string> = {
  python: "print('Hello from protected Python sandbox!')\n",
  javascript: "console.log('Hello from Node --permission sandbox!');\n",
  cpp: '#include <iostream>\nint main() {\n    std::cout << "Hello from protected C++ sandbox!" << std::endl;\n    return 0;\n}\n',
  java: 'public class Main {\n    public static void main(String[] args) {\n        System.out.println("Hello from protected Java sandbox!");\n    }\n}\n',
};

interface SandboxPanelProps {
  moduleId: string;
  starterCode?: Record<string, string>;
}

export function SandboxPanel({ moduleId, starterCode }: SandboxPanelProps) {
  const [language, setLanguage] = useState<SupportedLanguage>('python');
  const [code, setCode] = useState<string>(starterCode?.python ?? FALLBACK_TEMPLATES.python);
  const [stdinText, setStdinText] = useState('');
  const [running, setRunning] = useState(false);
  const [result, setResult] = useState<SandboxRunResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setCode(starterCode?.[language] ?? FALLBACK_TEMPLATES[language]);
    setResult(null);
    setError(null);
  }, [moduleId, language, starterCode]);

  async function handleRun() {
    setRunning(true);
    setError(null);
    try {
      const res = await executeSandboxCode(language, code, stdinText);
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Code execution request failed.');
    } finally {
      setRunning(false);
    }
  }

  return (
    <section className="gh-box" aria-label="Protected Server Code Sandbox">
      <div className="gh-box-header">
        <h2 className="gh-box-title">
          <Terminal size={16} aria-hidden="true" />
          Protected Server Code Sandbox
        </h2>
        <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexWrap: 'wrap' }}>
          <span className="gh-label gh-label-green" title="Isolated directory, stripped env, static/AST risk blocking, CPU & timeout limits">
            <ShieldCheck size={12} aria-hidden="true" /> Isolated Execution
          </span>
          <label htmlFor="sandbox-lang-select" className="mono" style={{ fontSize: 12, color: 'var(--gh-fg-muted)' }}>
            Language:
          </label>
          <select
            id="sandbox-lang-select"
            aria-label="Select programming language"
            value={language}
            onChange={(e) => setLanguage(e.target.value as SupportedLanguage)}
            style={{
              padding: '4px 8px',
              borderRadius: 6,
              border: '1px solid var(--gh-border-default)',
              background: 'var(--gh-canvas-default)',
              fontSize: 13,
            }}
          >
            <option value="python">Python 3</option>
            <option value="javascript">JavaScript (Node.js)</option>
            <option value="cpp">C++ 17 (g++)</option>
            <option value="java">Java (JDK)</option>
          </select>
          <button
            type="button"
            className="btn"
            onClick={() => {
              setCode(starterCode?.[language] ?? FALLBACK_TEMPLATES[language]);
              setResult(null);
              setError(null);
            }}
          >
            <RotateCcw size={13} /> Reset Code
          </button>
          <button type="button" className="btn btn-primary" onClick={handleRun} disabled={running}>
            <Play size={13} /> {running ? 'Running...' : 'Run Code'}
          </button>
        </div>
      </div>

      <div className="gh-box-body">
        <textarea
          className="sandbox-editor mono"
          aria-label="Sandbox code editor"
          value={code}
          onChange={(e) => setCode(e.target.value)}
          spellCheck={false}
        />

        <div style={{ marginTop: 10 }}>
          <label htmlFor="sandbox-stdin" style={{ fontSize: 12, fontWeight: 600, color: 'var(--gh-fg-muted)' }}>
            Optional Standard Input (stdin)
          </label>
          <input
            id="sandbox-stdin"
            type="text"
            className="mono"
            value={stdinText}
            onChange={(e) => setStdinText(e.target.value)}
            placeholder="Optional input lines passed to program stdin..."
            style={{
              width: '100%',
              marginTop: 4,
              padding: '6px 10px',
              borderRadius: 6,
              border: '1px solid var(--gh-border-default)',
              fontSize: 12.5,
            }}
          />
        </div>

        {error && <div className="error-box" style={{ marginTop: 10 }}>{error}</div>}

        {result && (
          <div className="sandbox-terminal mono" aria-label="Sandbox execution output">
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6, color: '#8b949e', fontSize: 12 }}>
              <span>
                Status:{' '}
                <strong style={{ color: result.accepted ? '#3fb950' : '#f85149' }}>
                  {result.blocked_reason
                    ? 'BLOCKED (Risky Code Protection)'
                    : result.timed_out
                      ? 'TIMED OUT'
                      : result.accepted
                        ? 'SUCCESS (exit 0)'
                        : `ERROR (exit ${result.exit_code})`}
                </strong>
              </span>
              <span>{result.execution_time_ms} ms</span>
            </div>

            {result.blocked_reason && (
              <div style={{ color: '#f85149' }}>Blocked: {result.blocked_reason}</div>
            )}
            {result.stdout && (
              <div>
                <div style={{ color: '#8b949e', fontSize: 11 }}>stdout:</div>
                <div>{result.stdout}</div>
              </div>
            )}
            {result.stderr && (
              <div style={{ marginTop: 6, color: '#ffa198' }}>
                <div style={{ color: '#8b949e', fontSize: 11 }}>stderr:</div>
                <div>{result.stderr}</div>
              </div>
            )}
            {!result.blocked_reason && !result.stdout && !result.stderr && (
              <div style={{ color: '#8b949e' }}>(Program finished with no output)</div>
            )}
          </div>
        )}
      </div>
    </section>
  );
}
