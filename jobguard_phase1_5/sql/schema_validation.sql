-- Validate posting ID uniqueness
SELECT 'postings' AS table_name,
       COUNT(*) AS total_rows,
       COUNT(DISTINCT posting_id) AS unique_ids,
       COUNT(*) - COUNT(posting_id) AS null_ids
FROM public.postings
UNION ALL
SELECT 'company_details', COUNT(*),
       COUNT(DISTINCT posting_id),
       COUNT(*) - COUNT(posting_id)
FROM public.company_details
UNION ALL
SELECT 'recruiters', COUNT(*),
       COUNT(DISTINCT posting_id),
       COUNT(*) - COUNT(posting_id)
FROM public.recruiters
UNION ALL
SELECT 'fraud_signals', COUNT(*),
       COUNT(DISTINCT posting_id),
       COUNT(*) - COUNT(posting_id)
FROM public.fraud_signals;

-- Validate relationships
SELECT 'company_details' AS table_name,
       COUNT(*) AS unmatched_ids
FROM public.company_details c
WHERE NOT EXISTS (
    SELECT 1 FROM public.postings p
    WHERE p.posting_id = c.posting_id
)
UNION ALL
SELECT 'recruiters', COUNT(*)
FROM public.recruiters r
WHERE NOT EXISTS (
    SELECT 1 FROM public.postings p
    WHERE p.posting_id = r.posting_id
)
UNION ALL
SELECT 'fraud_signals', COUNT(*)
FROM public.fraud_signals f
WHERE NOT EXISTS (
    SELECT 1 FROM public.postings p
    WHERE p.posting_id = f.posting_id
);

-- Check database constraints
SELECT table_name, constraint_name, constraint_type
FROM information_schema.table_constraints
WHERE table_schema = 'public'
AND table_name IN (
    'postings', 'company_details',
    'recruiters', 'fraud_signals'
)
AND constraint_type IN (
    'PRIMARY KEY', 'FOREIGN KEY', 'UNIQUE'
)
ORDER BY table_name, constraint_type;
