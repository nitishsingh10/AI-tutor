import { useState } from 'react';
import { Code2, Play } from 'lucide-react';
import { runSandboxCode } from '../api';
import type { SandboxEvaluationResult } from '../types';

const DEFAULT_STARTER = `def binary_search(arr, target):
    low = 0
    high = len(arr) - 1
    while low <= high:
        mid = (low + high) // 2
        if arr[mid] == target:
            return mid
        elif arr[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return -1
`;

interface SandboxPanelProps {
  sessionId: string;
}

export function SandboxPanel({ sessionId }: SandboxPanelProps) {
  const [code, setCode] = useState(DEFAULT_STARTER);
  const [result, setResult] = useState<SandboxEvaluationResult | null>(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleRun() {
    setRunning(true);
    setError(null);
    try {
      const res = await runSandboxCode(sessionId, code);
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to evaluate code');
    } finally {
      setRunning(false);
    }
  }

  return (
    <details className="card" style={{ padding: '14px 20px' }}>
      <summary style={{ cursor: 'pointer', fontWeight: 700, display: 'flex', alignItems: 'center', gap: 8 }}>
        <Code2 size={17} aria-hidden="true" />
        Optional Stretch: Isolated Python Code Check (Does not replace written explanation)
      </summary>
      <div style={{ marginTop: 12 }}>
        <textarea
          className="mono"
          aria-label="Optional Python Binary Search code editor"
          value={code}
          onChange={(e) => setCode(e.target.value)}
          style={{
            width: '100%',
            minHeight: 160,
            padding: 12,
            borderRadius: 10,
            border: '1px solid var(--border)',
            fontSize: '0.85rem',
          }}
        />
        <div style={{ marginTop: 10, display: 'flex', alignItems: 'center', gap: 12 }}>
          <button type="button" className="btn btn-secondary" onClick={handleRun} disabled={running}>
            <Play size={14} /> {running ? 'Running in sandbox...' : 'Run Concept Card Test Cases'}
          </button>
          {result && (
            <span className={`pill ${result.accepted ? 'pill-emerald' : 'pill-amber'}`}>
              {result.passed_count} / {result.total_count} passed
            </span>
          )}
        </div>
        {error && <div className="error-box" style={{ marginTop: 10 }}>{error}</div>}
        {result?.error && <div className="error-box" style={{ marginTop: 10 }}>{result.error}</div>}
        {result && result.results.length > 0 && (
          <div style={{ marginTop: 10, fontSize: '0.82rem' }} className="mono">
            {result.results.map((tc, i) => (
              <div key={i} style={{ padding: '4px 0' }}>
                {tc.passed ? 'PASS' : 'FAIL'} | arr={JSON.stringify(tc.array)} target={tc.target} expected={tc.expected} actual={String(tc.actual)}
              </div>
            ))}
          </div>
        )}
      </div>
    </details>
  );
}
