
-- JobGuard local PostgreSQL constraint tests
-- Run against the proposed local schema only.
-- Do not run against the shared Supabase database.

BEGIN;

INSERT INTO jobguard_phase15.data_sources
(source_id, source_kind, source_uri, loaded_at)
VALUES ('test', 'local', 'test.csv', now()::text);

INSERT INTO jobguard_phase15.postings
(posting_id, source_id, external_id, title)
VALUES ('test:1', 'test', '1', 'Test posting');

INSERT INTO jobguard_phase15.posting_labels
(posting_id, fraud_label, label_source)
VALUES ('test:1', 0, 'test');

DO $$
BEGIN
    RAISE NOTICE 'PASS: Valid records inserted';

    BEGIN
        INSERT INTO jobguard_phase15.postings
        (posting_id, source_id, external_id)
        VALUES ('test:1', 'test', '2');

        RAISE EXCEPTION 'FAIL: Duplicate ID accepted';
    EXCEPTION WHEN unique_violation THEN
        RAISE NOTICE 'PASS: Primary key enforced';
    END;

    BEGIN
        INSERT INTO jobguard_phase15.posting_labels
        VALUES ('nonexistent', 0, 'test');

        RAISE EXCEPTION 'FAIL: Orphan record accepted';
    EXCEPTION WHEN foreign_key_violation THEN
        RAISE NOTICE 'PASS: Foreign key enforced';
    END;

    BEGIN
        UPDATE jobguard_phase15.posting_labels
        SET fraud_label = 5
        WHERE posting_id = 'test:1';

        RAISE EXCEPTION 'FAIL: Invalid label accepted';
    EXCEPTION WHEN check_violation THEN
        RAISE NOTICE 'PASS: Binary label constraint enforced';
    END;

    BEGIN
        INSERT INTO jobguard_phase15.postings
        (posting_id, source_id, external_id)
        VALUES (NULL, 'test', '3');

        RAISE EXCEPTION 'FAIL: Null ID accepted';
    EXCEPTION WHEN not_null_violation THEN
        RAISE NOTICE 'PASS: Null ID rejected';
    END;
END $$;

ROLLBACK;