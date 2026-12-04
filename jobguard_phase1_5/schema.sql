-- Run only through the guarded database command. No changes to public tables.
CREATE SCHEMA jobguard_phase15;
REVOKE ALL ON SCHEMA jobguard_phase15 FROM PUBLIC, anon, authenticated;
CREATE TABLE jobguard_phase15.package_version (version INTEGER PRIMARY KEY CHECK(version=1));
INSERT INTO jobguard_phase15.package_version VALUES (1);
CREATE TABLE jobguard_phase15.data_sources (
 source_id TEXT PRIMARY KEY, source_kind TEXT NOT NULL, source_uri TEXT NOT NULL,
 input_sha256 TEXT, loaded_at TEXT NOT NULL
);
CREATE TABLE jobguard_phase15.postings (
 posting_id TEXT PRIMARY KEY, source_id TEXT NOT NULL REFERENCES jobguard_phase15.data_sources(source_id),
 external_id TEXT NOT NULL, title TEXT, company_name TEXT, location TEXT,
 employment_type TEXT, industry TEXT, source_url TEXT, source_updated_at TEXT,
 ingested_at TEXT, UNIQUE(source_id, external_id)
);
CREATE TABLE jobguard_phase15.posting_labels (
 posting_id TEXT PRIMARY KEY REFERENCES jobguard_phase15.postings(posting_id),
 fraud_label SMALLINT NOT NULL CHECK (fraud_label IN (0,1)), label_source TEXT NOT NULL
);
CREATE TABLE jobguard_phase15.posting_text (
 posting_id TEXT PRIMARY KEY REFERENCES jobguard_phase15.postings(posting_id),
 description TEXT, description_clean TEXT, description_length BIGINT, word_count BIGINT
);
CREATE TABLE jobguard_phase15.company_features (
 posting_id TEXT PRIMARY KEY REFERENCES jobguard_phase15.postings(posting_id),
 company_size TEXT, company_age DOUBLE PRECISION, linkedin_presence DOUBLE PRECISION,
 website_available DOUBLE PRECISION, domain_age_months DOUBLE PRECISION
);
CREATE TABLE jobguard_phase15.recruiter_features (
 posting_id TEXT PRIMARY KEY REFERENCES jobguard_phase15.postings(posting_id),
 recruiter_email_type TEXT, recruiter_experience_years DOUBLE PRECISION,
 suspicious_email_domain DOUBLE PRECISION, recruiter_response_time_hours DOUBLE PRECISION,
 social_media_presence DOUBLE PRECISION
);
CREATE TABLE jobguard_phase15.structured_posting_features (
 posting_id TEXT PRIMARY KEY REFERENCES jobguard_phase15.postings(posting_id),
 posting_date TEXT, employment_type TEXT, work_mode TEXT, stipend DOUBLE PRECISION,
 job_description_length DOUBLE PRECISION
);
CREATE TABLE jobguard_phase15.fraud_features (
 posting_id TEXT PRIMARY KEY REFERENCES jobguard_phase15.postings(posting_id),
 verification_status DOUBLE PRECISION, unrealistic_salary_flag DOUBLE PRECISION,
 payment_required DOUBLE PRECISION, registration_fee DOUBLE PRECISION,
 grammatical_errors DOUBLE PRECISION, vague_description_score DOUBLE PRECISION,
 urgency_score DOUBLE PRECISION, keyword_spam_score DOUBLE PRECISION,
 fake_certificate_offer DOUBLE PRECISION, emotional_manipulation_score DOUBLE PRECISION,
 phishing_language_score DOUBLE PRECISION, trust_signal_score DOUBLE PRECISION
);
CREATE INDEX postings_source_idx ON jobguard_phase15.postings(source_id);
CREATE TABLE IF NOT EXISTS jobguard_phase15.predictions (
  posting_id   TEXT REFERENCES jobguard_phase15.postings(posting_id),
  model        TEXT NOT NULL,
  fraud_score  DOUBLE PRECISION NOT NULL,
  threshold    DOUBLE PRECISION NOT NULL,
  flagged      BOOLEAN NOT NULL,
  scored_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (posting_id, model)
);
REVOKE ALL ON ALL TABLES IN SCHEMA jobguard_phase15 FROM PUBLIC, anon, authenticated;
