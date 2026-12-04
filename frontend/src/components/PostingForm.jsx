import { useEffect, useRef, useState } from "react";
import { EXAMPLE_POSTING } from "../examplePosting.js";
import { FIELDS, NUMERIC_FIELDS, BINARY_FIELDS, structuredInput } from "../structuredInput.js";

const MIN_CHARS = 50;
const MAX_CHARS = 20000;

// Common details first; less accessible details remain available in Advanced.
const BASIC_FIELDS = ["payment_required", "registration_fee", "website_available", "linkedin_presence"];
// Options come from the values that actually occur in the internship dataset.
const CHOICES = {
  employment_type: ["Full-Time", "Part-Time", "Internship", "Contract"],
  work_mode: ["Remote", "Hybrid", "Onsite"],
  industry: ["AI", "Cybersecurity", "E-Commerce", "EdTech", "FinTech", "Gaming", "Healthcare", "Marketing", "Software", ["Other", "Other (not in this list)"]],
  company_size: [["Startup", "Startup (a small founding team)"], ["Small", "Small company"], ["Medium", "Medium company"], ["Enterprise", "Enterprise (a very large company)"]],
  recruiter_email_type: [["Corporate", "Company address (name@company.com)"], ["Free", "Free address (Gmail, Yahoo, Outlook and similar)"]],
};
// Hidden: the answer is not something a user can know, or the app can work it out from the pasted text.
const HIDDEN = ["verification_status", "job_description_length"];
const ERROR_OPTIONS = Array.from({ length: 11 }, (_, n) => n);
const LABELS = {
  employment_type: "Employment type",
  work_mode: "Work mode",
  industry: "Industry",
  company_size: "Company size",
  recruiter_email_type: "Recruiter's email address",
  grammatical_errors: "Spelling or grammar mistakes in the listing",
  payment_required: "Does the employer require payment?",
  registration_fee: "Fee the employer asks you to pay (enter 0 if none)",
  website_available: "Does the company have a website?",
  linkedin_presence: "Does the company have a LinkedIn presence?",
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
        {CHOICES[key] ? (
          <select id={`field-${key}`} aria-invalid={touched && invalid.includes(key)} value={fields[key] ?? ""} onChange={(e) => update(key, e.target.value)}>
            <option value="">Not sure / not provided</option>
            {CHOICES[key].map((c) => { const [v, t] = Array.isArray(c) ? c : [c, c]; return <option key={v} value={v}>{t}</option>; })}
          </select>
        ) : key === "grammatical_errors" ? (
          <select id={`field-${key}`} aria-invalid={touched && invalid.includes(key)} value={fields[key] ?? ""} onChange={(e) => update(key, e.target.value)}>
            <option value="">Not sure / not provided</option>
            <option value="0">None</option>
            {ERROR_OPTIONS.slice(1).map((n) => <option key={n} value={n}>{n === 10 ? "10 or more" : n}</option>)}
          </select>
        ) : BINARY_FIELDS.has(key) ? (
          <select id={`field-${key}`} aria-invalid={touched && invalid.includes(key)} value={fields[key] ?? ""} onChange={(e) => update(key, e.target.value)}>
            <option value="">Unknown / not provided</option>
            <option value="0">No</option>
            <option value="1">Yes</option>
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
              <p className="helper">Leave unknown details blank. You can analyze a description without any structured information.</p>
              {BASIC_FIELDS.map(renderField)}
              <details>
                <summary>Advanced details (optional)</summary>
                <p className="helper">Fill in only what you know. Anything left blank is not guessed.</p>
                {FIELDS.filter((key) => !BASIC_FIELDS.includes(key) && !HIDDEN.includes(key)).map(renderField)}
              </details>
              <p className="hint" aria-live="polite">{supplied} details entered. They help the written explanation. The separate structured score needs a complete set of details, so it is usually not available.</p>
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
