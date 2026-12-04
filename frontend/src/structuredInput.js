// Same feature names as NUM + CAT + EXTRA in the extended model.
export const NUMERIC_FIELDS = ["company_age", "linkedin_presence", "website_available",
  "domain_age_months", "stipend", "job_description_length", "recruiter_experience_years",
  "recruiter_response_time_hours", "social_media_presence", "payment_required",
  "registration_fee", "grammatical_errors", "verification_status"];
const CATEGORY_FIELDS = ["employment_type", "work_mode", "industry", "company_size", "recruiter_email_type"];
export const FIELDS = [...NUMERIC_FIELDS, ...CATEGORY_FIELDS];
export const BINARY_FIELDS = new Set(["linkedin_presence", "website_available", "social_media_presence", "payment_required", "verification_status"]);

// Empty fields are omitted, never converted to zero. Zero is a valid supplied value.
export function structuredInput(fields) {
  const record = {};
  const invalid = [];
  for (const key of FIELDS) {
    const value = String(fields[key] ?? "").trim();
    if (!value) continue;
    if (NUMERIC_FIELDS.includes(key)) {
      const n = Number(value);
      if (!Number.isFinite(n) || n < 0 || (BINARY_FIELDS.has(key) && n !== 0 && n !== 1)) {
        invalid.push(key);
        continue;
      }
      record[key] = n;
    } else {
      record[key] = value;
    }
  }
  return { record: Object.keys(record).length ? record : null, invalid };
}
