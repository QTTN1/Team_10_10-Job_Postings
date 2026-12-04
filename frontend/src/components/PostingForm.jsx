import { useEffect, useRef, useState } from "react";
import { EXAMPLE_POSTING } from "../examplePosting.js";
import { FIELDS, NUMERIC_FIELDS, BINARY_FIELDS, structuredInput } from "../structuredInput.js";

const MIN_CHARS = 50;
const MAX_CHARS = 20000;

// Common details first; less accessible details remain available in Advanced.
const BASIC_FIELDS = ["payment_required", "registration_fee", "website_available", "linkedin_presence"];
const LABELS = {
  payment_required: "Does the employer require payment?",
  registration_fee: "Registration fee (dataset units)",
  website_available: "Does the company have a website?",
  linkedin_presence: "Does the company have a LinkedIn presence?",
  verification_status: "Verification status in the dataset (0 or 1; meaning not documented, leave blank if unsure)",
  social_media_presence: "Does the company have a social media presence?",
  company_age: "Company age (years)",
  domain_age_months: "Domain age (months)",
  stipend: "Stipend (dataset units)",
  recruiter_experience_years: "Recruiter experience (years)",
  recruiter_response_time_hours: "Recruiter response time (hours)",
};

export default function PostingForm({ initialText = "", initialRecord = null, allowStructured = false, focusOnMount = false, onSubmit }) {
  const [text, setText] = useState(initialText);
  const [includeStructured, setIncludeStructured] = useState(allowStructured && initialRecord !== null);
  const [fields, setFields] = useState(initialRecord || {});
  const [touched, setTouched] = useState(false);
  const areaRef = useRef(null);

  useEffect(() => {
    if (focusOnMount) areaRef.current?.focus();
  }, [focusOnMount]);

  const useStructured = allowStructured && includeStructured;
  const { record, invalid } = useStructured ? structuredInput(fields) : { record: null, invalid: [] };
  const supplied = Object.keys(record || {}).length;
  const tooShort = text.trim().length < MIN_CHARS && (text.trim().length > 0 || !record);
  const update = (key, value) => setFields((previous) => ({ ...previous, [key]: value }));

  function handleSubmit(e) {
    e.preventDefault();
    setTouched(true);
    if (tooShort) {
      areaRef.current?.focus();
      return;
    }
    if (invalid.length) return;
    onSubmit(text.trim(), record);
  }

  function renderField(key) {
    return (
      <div key={key} style={{ marginBottom: "0.6rem" }}>
        <label htmlFor={`field-${key}`}>{LABELS[key] || key.replaceAll("_", " ")}</label>
        {BINARY_FIELDS.has(key) ? (
          <select id={`field-${key}`} aria-invalid={touched && invalid.includes(key)} value={fields[key] ?? ""} onChange={(e) => update(key, e.target.value)}>
            <option value="">Unknown / not provided</option>
            <option value="0">{key === "verification_status" ? "0" : "No"}</option>
            <option value="1">{key === "verification_status" ? "1" : "Yes"}</option>
          </select>
        ) : (
          <input id={`field-${key}`} aria-invalid={touched && invalid.includes(key)} type={NUMERIC_FIELDS.includes(key) ? "number" : "text"}
            min={NUMERIC_FIELDS.includes(key) ? 0 : undefined} step="any" placeholder="Unknown / not provided"
            value={fields[key] ?? ""} onChange={(e) => update(key, e.target.value)} />
        )}
      </div>
    );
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
          Please paste at least {MIN_CHARS} characters, or leave the description empty and provide known structured details.
        </div>
      )}

      {allowStructured && (
        <section>
          <label><input type="checkbox" checked={includeStructured}
            onChange={(e) => setIncludeStructured(e.target.checked)} /> Additional employer information (optional)</label>
          {useStructured && (
            <fieldset>
              <legend>Tell us what you know</legend>
              <p className="helper">Leave unknown details blank. You can analyze a description without any structured information. All 18 valid fields are needed for the separate structured model score; partial details can still support the explanation.</p>
              {BASIC_FIELDS.map(renderField)}
              <details>
                <summary>Advanced details (optional)</summary>
                <p className="helper">Use the internship dataset's category values and units if known. Do not guess.</p>
                {FIELDS.filter((key) => !BASIC_FIELDS.includes(key)).map(renderField)}
              </details>
              <p className="hint" aria-live="polite">{supplied} of {FIELDS.length} details supplied. {supplied === FIELDS.length ? "Structured score available if values are valid." : "A structured score requires all 18 details."}</p>
              {touched && invalid.length > 0 && <p className="field-error" role="alert">Correct or clear invalid fields: {invalid.join(", ")}.</p>}
            </fieldset>
          )}
        </section>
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
