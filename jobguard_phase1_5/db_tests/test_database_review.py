import pytest
from jobguard_phase1_5.database_review import check_integrity, validate_prediction_rows, review_database


def report():
    tables = ['postings', 'company_details', 'recruiters', 'fraud_signals']
    return {'key_checks': [dict(table_name=t, rows=2, null_ids=0, duplicate_nonnull_rows=0) for t in tables],
            'relationship_checks': [dict(child_table=t, orphan_child_rows=0, parent_rows_without_child=0) for t in tables[1:]],
            'constraints': []}


def test_integrity_does_not_imply_constraints():
    result = check_integrity(report())
    assert result['complete_one_to_one_coverage']
    assert not result['declared_primary_keys']
    assert not result['declared_foreign_keys']


def test_integrity_failures():
    r = report()
    r['relationship_checks'][0]['orphan_child_rows'] = 1
    assert not check_integrity(r)['complete_one_to_one_coverage']
    r['key_checks'][1]['duplicate_nonnull_rows'] = 1
    assert not check_integrity(r)['unique_nonnull_ids']
    r['key_checks'].pop()
    assert not check_integrity(r)['all_four_tables_checked']


def postings():
    return [{'posting_id': 'public:1', 'source_id': 'public', 'fraud_label': None}]


def predictions(**changes):
    return [dict(posting_id='public:1', source_id='public', score=.7, threshold=.6, flagged=True) | changes]


def test_prediction_alignment():
    assert validate_prediction_rows(postings(), predictions())['all_ids_match']


@pytest.mark.parametrize('changes', [{'posting_id': 'public:2'}, {'score': float('nan')}, {'score': 1.2}, {'flagged': False}, {'source_id': 'other'}, {'threshold': 2}])
def test_invalid_predictions(changes):
    with pytest.raises(ValueError):
        validate_prediction_rows(postings(), predictions(**changes))


def test_unknown_labels_and_duplicates():
    with pytest.raises(ValueError):
        validate_prediction_rows(postings() * 2, predictions())
    with pytest.raises(ValueError):
        validate_prediction_rows([dict(postings()[0], fraud_label=0)], predictions())


class FakeConnection:
    read_only = False
    def __init__(self, allow=True):
        self.allow = allow
        self.calls = []
    def __enter__(self): return self
    def __exit__(self, *args): pass
    def cursor(self): return self
    def execute(self, statement):
        self.calls.append(statement)
        assert self.read_only
    def fetchone(self):
        return ('on' if self.allow else 'off',) if len(self.calls) == 1 else (report(),)


def test_readonly_audit(tmp_path):
    conn = FakeConnection()
    result = review_database(tmp_path, tmp_path, connector=lambda root: conn)
    assert result['integrity_summary']['unique_nonnull_ids']
    assert len(conn.calls) == 2
    assert (tmp_path / 'reports/live_database_review.json').exists()


def test_refuse_writable_transaction(tmp_path):
    conn = FakeConnection(False)
    with pytest.raises(RuntimeError):
        review_database(tmp_path, tmp_path, connector=lambda root: conn)
    assert len(conn.calls) == 1
    assert not (tmp_path / 'reports/live_database_review.json').exists()
