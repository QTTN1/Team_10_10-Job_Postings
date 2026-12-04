-- Bounded analytical subset, not full historical population.
-- Historical label definitions may differ: always group by source.
SELECT p.source_id, COUNT(*) AS records, COUNT(l.fraud_label) AS labeled,
       COUNT(*) FILTER (WHERE l.fraud_label=1) AS fraudulent,
       AVG(l.fraud_label) AS labeled_fraud_rate
FROM jobguard_phase15.postings p LEFT JOIN jobguard_phase15.posting_labels l USING(posting_id)
GROUP BY p.source_id ORDER BY records DESC;

SELECT p.source_id, p.industry, COUNT(*) AS labeled_records, AVG(l.fraud_label) AS fraud_rate
FROM jobguard_phase15.postings p JOIN jobguard_phase15.posting_labels l USING(posting_id)
WHERE p.industry IS NOT NULL GROUP BY p.source_id,p.industry HAVING COUNT(*) >= 20
ORDER BY labeled_records DESC LIMIT 20;

SELECT p.source_id, COUNT(*) AS public_records, COUNT(t.posting_id) AS with_text,
       COUNT(l.posting_id) AS labeled_records
FROM jobguard_phase15.postings p LEFT JOIN jobguard_phase15.posting_text t USING(posting_id)
LEFT JOIN jobguard_phase15.posting_labels l USING(posting_id) WHERE p.source_id IN (SELECT source_id FROM jobguard_phase15.data_sources WHERE source_kind='public_job_board')
GROUP BY p.source_id;

SELECT l.label_source, recruiter_email_type, COUNT(*) AS n, AVG(l.fraud_label) AS fraud_rate
FROM jobguard_phase15.recruiter_features r JOIN jobguard_phase15.posting_labels l USING(posting_id)
GROUP BY l.label_source, recruiter_email_type ORDER BY n DESC;

SELECT p.source_id, COUNT(*) AS n,
       COUNT(*) FILTER (WHERE p.location IS NULL OR trim(p.location)='') AS missing_location,
       COUNT(*) FILTER (WHERE p.title IS NULL OR trim(p.title)='') AS missing_title
FROM jobguard_phase15.postings p GROUP BY p.source_id;
