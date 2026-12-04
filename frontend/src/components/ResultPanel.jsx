import { useEffect, useRef } from "react";
import { sourceLabel, fixedNote, similarityText } from "../sourceLabels.js";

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

function LegacyResultPanel({ result, onReset }) {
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

function AssessmentPanel({ result, onReset }) {
  const headingRef = useRef(null);
  useEffect(() => { headingRef.current?.focus(); }, []);
  const explanation = result.explanation;
  return (
    <div className="card result assessment-report">
      <style>{`@media print { .assessment-report .actions { display: none !important; } .assessment-report { box-shadow: none; border: none; } }`}</style>
      <h2 tabIndex={-1} ref={headingRef}>JobGuard — Assessment Report</h2>
      <p className="helper">Independent model results and evidence-grounded assessment</p>
      <details>
        <summary>How to read this report</summary>
        <p>JobGuard scores the wording of the listing with a model trained on past real and fraudulent postings. A score above the threshold is flagged. It is an estimate, not proof either way.</p>
        <p>It then looks for past postings with similar wording and shows them with the label the dataset gave them. Similar wording does not mean the listing is the same, and an old label does not prove anything about yours.</p>
        <p>The written explanation comes from a small AI model. It can mix up details, so check it against the listing itself.</p>
      </details>
      {Object.entries(result.predictions).map(([branch, prediction]) => {
        if (!prediction) return null;
        const title = branch === "nlp" ? "NLP (job description)" : "Extended structured model";
        if (!prediction.available) return <section key={branch}><h3>{title}</h3>
          <p><strong>Not scored — incomplete information.</strong> Known details can inform the explanation, but they are not a structured model prediction. Unknown values were not guessed.</p>
          <details><summary>Missing or invalid fields ({prediction.missing_fields.length + prediction.invalid_fields.length})</summary>
            <p>{[...prediction.missing_fields, ...prediction.invalid_fields].join(", ")}</p></details></section>;
        const v = verdictFor(prediction.flagged);
        return <section key={branch}>
          <h3>{title}</h3>
          <div className={`verdict ${v.cls}`}><v.Icon /><div>
            <h4>{v.title}</h4><p>{v.note}</p>
            <p className="score">Model score: {prediction.score.toFixed(3)}
              {prediction.threshold !== null && ` (flag threshold ${prediction.threshold.toFixed(3)})`}</p>
          </div></div>
          <p className="hint">Model: {prediction.model}</p>
        </section>;
      })}
      {explanation && <section>
        <h3>{explanation.mode === "rag" ? "RAG explanation" : explanation.mode === "llm_without_retrieval" ? "LLM explanation (no retrieval)" : "Model summary (no validated LLM explanation)"}</h3>
        <p>{explanation.summary}</p>
        {explanation.llm_model && <p className="hint">LLM: {explanation.llm_model}; quote validation: {explanation.quote_validation}</p>}
        {explanation.reason && <p className="hint">{explanation.reason}</p>}
        {(explanation.observations || []).map((item, i) => <div key={i}>
          <p><strong>{sourceLabel(item.source)}</strong></p>
          <blockquote>{item.quote}</blockquote>
          <p>{fixedNote(item.source) ?? item.interpretation}</p>
        </div>)}
        {explanation.limitation && <p className="hint">{explanation.limitation}</p>}
      </section>}
      {result.evidence.length > 0 && <section>
        <h3>Retrieved historical examples</h3>
        <p className="hint">Expand any example to see its passage and the label the dataset gave it.</p>
        <p className="helper">Similarity and historical dataset labels are not proof of fraud in the submitted posting.</p>
        {result.evidence.map((item) => <details key={item.evidence_id}>
          <summary>{item.evidence_id}: {item.title || item.posting_id} — {similarityText(item.similarity)}</summary>
          <p>Historical label: {item.historical_label === 1 ? "Fraudulent" : item.historical_label === 0 ? "Real" : "Unknown"}</p>
          <p>{item.text}</p>
        </details>)}
      </section>}
      <section><h3>Recommended verification steps</h3><p>Confirm the employer and recruiter using official contact information. Do not pay to apply or share sensitive personal information with an unverified recruiter.</p></section>
      <p className="hint">{result.warning}</p>
      <div className="actions"><button type="button" className="btn btn-secondary" onClick={() => window.print()}>Print / Save as PDF</button><button type="button" className="btn btn-primary" onClick={onReset}>Check another listing</button></div>
    </div>
  );
}

export default function ResultPanel(props) {
  return props.result.predictions ? <AssessmentPanel {...props} /> : <LegacyResultPanel {...props} />;
}
