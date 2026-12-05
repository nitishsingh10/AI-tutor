import { useEffect, useState } from 'react';
import ArrayScene3D from './ArrayScene3D';

const values = [5, 11, 18, 23, 31, 41, 57];
const trace = [
  {
    state: { low: 0, high: 6, mid: 3, target: 41, mid_value: 23 },
    caption: '41 is greater than 23, so the search keeps the right half.',
  },
  {
    state: { low: 4, high: 6, mid: 5, target: 41, mid_value: 41 },
    caption: 'The next midpoint is 41 at index 5.',
  },
  {
    state: { low: 4, high: 6, mid: 5, target: 41, mid_value: 41, found: true },
    caption: 'The target is found. Two comparisons narrowed seven values to one.',
  },
];

export default function HeroTracePreview() {
  const [step, setStep] = useState(0);
  const [webglAvailable, setWebglAvailable] = useState(true);

  useEffect(() => {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const timer = window.setInterval(() => setStep((current) => (current + 1) % trace.length), 2600);
    return () => window.clearInterval(timer);
  }, []);

  return (
    <div className="hero-trace-preview">
      <div className="hero-preview-heading">
        <span><i className="scene-live-mark" aria-hidden="true" /> Binary search trace</span>
        <span aria-live="off">Step {step + 1} of {trace.length}</span>
      </div>
      <div className="hero-preview-scene">
        {webglAvailable ? <ArrayScene3D values={values} state={trace[step].state} onUnavailable={() => setWebglAvailable(false)} /> : (
          <div className="hero-preview-fallback" aria-label="Binary search example values">
            {values.map((value, index) => {
              const currentIndex = step === 0 ? 3 : 5;
              const tone = index === currentIndex ? (step === 2 ? 'is-found' : 'is-current') : step > 0 && index < 4 ? 'is-discarded' : '';
              return <span className={tone} key={value}>{value}</span>;
            })}
          </div>
        )}
      </div>
      <div className="hero-preview-caption">
        <p aria-live="off">{trace[step].caption}</p>
        <strong>Target <span>41</span></strong>
      </div>
    </div>
  );
}
