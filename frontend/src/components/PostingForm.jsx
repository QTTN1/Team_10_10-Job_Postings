import { useEffect, useRef, useState } from "react";
import { EXAMPLE_POSTING } from "../examplePosting.js";

const MIN_CHARS = 50;
const MAX_CHARS = 20000;

export default function PostingForm({ initialText = "", focusOnMount = false, onSubmit }) {
  const [text, setText] = useState(initialText);
  const [touched, setTouched] = useState(false);
  const areaRef = useRef(null);

  useEffect(() => {
    if (focusOnMount) areaRef.current?.focus();
  }, [focusOnMount]);

  const tooShort = text.trim().length < MIN_CHARS;

  function handleSubmit(e) {
    e.preventDefault();
    setTouched(true);
    if (tooShort) {
      areaRef.current?.focus();
      return;
    }
    onSubmit(text.trim());
  }

  return (
    <form onSubmit={handleSubmit} className="card" noValidate>
      <label htmlFor="posting-text">Job description</label>
      <p className="helper" id="posting-help">
        Copy only the job description from the listing, starting at the first line of the role
        details, and paste it here. Leave out the job title, company name and page header: extra
        text outside the description can change the result a lot.
      </p>
      <textarea
        id="posting-text"
        ref={areaRef}
        rows={14}
        maxLength={MAX_CHARS}
        placeholder="Paste the text of the job listing: what the role involves, requirements, pay and how to apply."
        value={text}
        onChange={(e) => setText(e.target.value)}
        aria-invalid={touched && tooShort}
        aria-describedby={touched && tooShort ? "posting-help posting-hint posting-error" : "posting-help posting-hint"}
      />
      <div className="hint" id="posting-hint">
        {text.length.toLocaleString()} / {MAX_CHARS.toLocaleString()} characters
      </div>
      {touched && tooShort && (
        <div className="field-error" id="posting-error" role="alert">
          Please paste at least {MIN_CHARS} characters so there is enough text to analyze.
        </div>
      )}

      <div className="actions">
        <button type="submit" className="btn btn-primary">Analyze listing</button>
        <button type="button" className="btn btn-secondary" onClick={() => setText(EXAMPLE_POSTING)}>
          Use example listing
        </button>
        {text && (
          <button type="button" className="btn btn-secondary" onClick={() => setText("")}>
            Clear
          </button>
        )}
      </div>
    </form>
  );
}
