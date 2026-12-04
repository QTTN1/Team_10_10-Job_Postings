-- Database storage usage
SELECT
    schemaname,
    relname AS table_name,
    pg_size_pretty(pg_total_relation_size(relid)) AS total_size,
    n_live_tup AS estimated_rows
FROM pg_stat_user_tables
ORDER BY pg_total_relation_size(relid) DESC;

-- Existing table schemas
SELECT table_name, column_name, data_type
FROM information_schema.columns
WHERE table_schema = 'public'
AND table_name IN (
    'postings', 'company_details',
    'recruiters', 'fraud_signals'
)
ORDER BY table_name, ordinal_position;

-- Label and source availability
SELECT table_name, column_name, data_type
FROM information_schema.columns
WHERE table_schema = 'public'
AND column_name IN (
    'is_fake_posting', 'fraudulent',
    'fraud_score', 'label', 'source', 'source_id'
);
