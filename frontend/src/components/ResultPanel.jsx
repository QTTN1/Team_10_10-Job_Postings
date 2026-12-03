import { useEffect, useRef } from "react";

// Works with the normalized result from normalize.js. The explanation, red flags and similar postings
// sections only appear when the backend sends them, so this works before and after RAG is connected.
// The verdict never relies on color alone: it always has words and an icon.
const WarnIcon = () => (
  <svg width="28" height="28" viewBox="0 0 24 24" aria-hidden="true" focusable="false">
    <path d="M12 3 2 20h20L12 3Z" fill="none" stroke="currentColor" strokeWidth="2" strokeLinejoin="round" />
    <path d="M12 10v5M12 17.5v.5" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
  </svg>
);
const CheckIcon = () => (
  <svg width="28" height="28" viewBox="0 0 24 24" aria-hidden="true" focusable="false">
    <circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" strokeWidth="2" />
    <path d="m8 12.5 3 3 5-6" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);
const InfoIcon = () => (
  <svg width="28" height="28" viewBox="0 0 24 24" aria-hidden="true" focusable="false">
    <circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" strokeWidth="2" />
    <path d="M12 11v5M12 7.5v.5" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
  </svg>
);

function verdictFor(flagged) {
  if (flagged === true) {
    return { title: "Flagged as potentially fraudulent", cls: "bad", Icon: WarnIcon,
      note: "The model found signs similar to known fraudulent listings." };
  }
  if (flagged === false) {
    return { title: "Not flagged", cls: "good", Icon: CheckIcon,
      note: "No fraud signals above the model's threshold. This does not guarantee the listing is legitimate." };
  }
  return { title: "Unclear", cls: "neutral", Icon: InfoIcon, note: "The model did not return a clear verdict." };
}

export default function ResultPanel({ result, onReset }) {
  const v = verdictFor(result.flagged);
  const headingRef = useRef(null);

  // Move focus to the result so keyboard and screen reader users land on it.
  useEffect(() => {
    headingRef.current?.focus();
  }, []);

  return (
    <div className="card result">
      <div className={`verdict ${v.cls}`}>
        <v.Icon />
        <div>
          <h2 tabIndex={-1} ref={headingRef}>{v.title}</h2>
          <p>{v.note}</p>
          <p className="score">
            Model score: {result.score.toFixed(2)}
            {result.threshold !== null && ` (flag threshold ${result.threshold.toFixed(2)})`}
          </p>
        </div>
      </div>

      {result.explanation && (
        <section>
          <h3>Why</h3>
          <p>{result.explanation}</p>
        </section>
      )}

      {result.red_flags.length > 0 && (
        <section>
          <h3>Red flags</h3>
          <ul>{result.red_flags.map((f) => <li key={f}>{f}</li>)}</ul>
        </section>
      )}

      {result.similar_postings.length > 0 && (
        <section>
          <h3>Similar known listings</h3>
          <ul>
            {result.similar_postings.map((p, i) => (
              <li key={i}>
                {p.title} ({p.label}
                {typeof p.similarity === "number" && `, ${Math.round(p.similarity * 100)}% similar`})
              </li>
            ))}
          </ul>
        </section>
      )}

      <p className="hint">{result.warning}</p>
      {result.model && <p className="hint">Model: {result.model}</p>}

      <div className="actions">
        <button type="button" className="btn btn-primary" onClick={onReset}>Check another listing</button>
      </div>
    </div>
  );
}
