-- JobGuard: read-only review of the EXISTING public schema.
-- One SELECT returns a single JSON report. Full counts/anti-joins can be slow.
-- No new tables, constraints, indexes, uploads, or credential changes.
WITH table_sizes AS (
    SELECT c.relname AS table_name,
           pg_total_relation_size(c.oid) AS total_bytes,
           pg_relation_size(c.oid) AS heap_bytes,
           pg_indexes_size(c.oid) AS index_bytes,
           c.relrowsecurity AS rls_enabled
    FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE n.nspname = 'public' AND c.relname IN ('postings', 'company_details', 'recruiters', 'fraud_signals')
      AND c.relkind IN ('r', 'p')
), columns AS (
    SELECT table_name, ordinal_position, column_name, data_type, is_nullable
    FROM information_schema.columns
    WHERE table_schema = 'public' AND table_name IN ('postings', 'company_details', 'recruiters', 'fraud_signals')
), constraints AS (
    SELECT c.relname AS table_name, k.conname AS constraint_name,
           k.contype::text AS constraint_type, k.convalidated AS validated,
           pg_get_constraintdef(k.oid) AS definition
    FROM pg_constraint k JOIN pg_class c ON c.oid = k.conrelid
    JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE n.nspname = 'public' AND c.relname IN ('postings', 'company_details', 'recruiters', 'fraud_signals')
      AND k.contype IN ('p', 'f', 'u')
), key_checks AS (
    SELECT 'postings' AS table_name, count(*) AS rows, count(*) - count(posting_id) AS null_ids, count(DISTINCT posting_id) AS distinct_nonnull_ids, count(posting_id) - count(DISTINCT posting_id) AS duplicate_nonnull_rows FROM public.postings
    UNION ALL
    SELECT 'company_details' AS table_name, count(*) AS rows, count(*) - count(posting_id) AS null_ids, count(DISTINCT posting_id) AS distinct_nonnull_ids, count(posting_id) - count(DISTINCT posting_id) AS duplicate_nonnull_rows FROM public.company_details
    UNION ALL
    SELECT 'recruiters' AS table_name, count(*) AS rows, count(*) - count(posting_id) AS null_ids, count(DISTINCT posting_id) AS distinct_nonnull_ids, count(posting_id) - count(DISTINCT posting_id) AS duplicate_nonnull_rows FROM public.recruiters
    UNION ALL
    SELECT 'fraud_signals' AS table_name, count(*) AS rows, count(*) - count(posting_id) AS null_ids, count(DISTINCT posting_id) AS distinct_nonnull_ids, count(posting_id) - count(DISTINCT posting_id) AS duplicate_nonnull_rows FROM public.fraud_signals
), relationship_checks AS (
    SELECT 'company_details' AS child_table,
        (SELECT count(*) FROM public.company_details c WHERE c.posting_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM public.postings p WHERE p.posting_id = c.posting_id)) AS orphan_child_rows,
        (SELECT count(*) FROM public.postings p WHERE p.posting_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM public.company_details c WHERE c.posting_id = p.posting_id)) AS parent_rows_without_child
    UNION ALL
    SELECT 'recruiters' AS child_table,
        (SELECT count(*) FROM public.recruiters c WHERE c.posting_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM public.postings p WHERE p.posting_id = c.posting_id)) AS orphan_child_rows,
        (SELECT count(*) FROM public.postings p WHERE p.posting_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM public.recruiters c WHERE c.posting_id = p.posting_id)) AS parent_rows_without_child
    UNION ALL
    SELECT 'fraud_signals' AS child_table,
        (SELECT count(*) FROM public.fraud_signals c WHERE c.posting_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM public.postings p WHERE p.posting_id = c.posting_id)) AS orphan_child_rows,
        (SELECT count(*) FROM public.postings p WHERE p.posting_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM public.fraud_signals c WHERE c.posting_id = p.posting_id)) AS parent_rows_without_child
), employment_counts AS (
    SELECT employment_type, count(*) AS postings
    FROM public.postings GROUP BY employment_type
), industry_counts AS (
    SELECT industry, count(*) AS company_rows
    FROM public.company_details GROUP BY industry
), payment_counts AS (
    SELECT payment_required, count(*) AS fraud_signal_rows
    FROM public.fraud_signals GROUP BY payment_required
), join_coverage AS (
    SELECT count(*) AS posting_rows,
           count(*) FILTER (WHERE EXISTS (SELECT 1 FROM public.company_details c WHERE c.posting_id = p.posting_id)) AS with_company,
           count(*) FILTER (WHERE EXISTS (SELECT 1 FROM public.recruiters r WHERE r.posting_id = p.posting_id)) AS with_recruiter,
           count(*) FILTER (WHERE EXISTS (SELECT 1 FROM public.fraud_signals f WHERE f.posting_id = p.posting_id)) AS with_fraud_signals,
           count(*) FILTER (WHERE EXISTS (SELECT 1 FROM public.company_details c WHERE c.posting_id = p.posting_id)
             AND EXISTS (SELECT 1 FROM public.recruiters r WHERE r.posting_id = p.posting_id)
             AND EXISTS (SELECT 1 FROM public.fraud_signals f WHERE f.posting_id = p.posting_id)) AS with_all_three
    FROM public.postings p
)
SELECT jsonb_build_object(
    'checked_at', CURRENT_TIMESTAMP,
    'database_bytes', pg_database_size(current_database()),
    'transaction_read_only', current_setting('transaction_read_only'),
    'table_sizes', (SELECT COALESCE(jsonb_agg(to_jsonb(t) ORDER BY table_name), '[]'::jsonb) FROM table_sizes t),
    'columns', (SELECT COALESCE(jsonb_agg(to_jsonb(t) ORDER BY table_name, ordinal_position), '[]'::jsonb) FROM columns t),
    'constraints', (SELECT COALESCE(jsonb_agg(to_jsonb(t) ORDER BY table_name, constraint_name), '[]'::jsonb) FROM constraints t),
    'key_checks', (SELECT jsonb_agg(to_jsonb(t) ORDER BY table_name) FROM key_checks t),
    'relationship_checks', (SELECT jsonb_agg(to_jsonb(t) ORDER BY child_table) FROM relationship_checks t),
    'analytics', jsonb_build_object(
        'employment_type', (SELECT jsonb_agg(to_jsonb(t) ORDER BY postings DESC) FROM employment_counts t),
        'industry', (SELECT jsonb_agg(to_jsonb(t) ORDER BY company_rows DESC) FROM industry_counts t),
        'payment_required', (SELECT jsonb_agg(to_jsonb(t) ORDER BY fraud_signal_rows DESC) FROM payment_counts t),
        'join_coverage', (SELECT to_jsonb(t) FROM join_coverage t)
    )
) AS database_review;
