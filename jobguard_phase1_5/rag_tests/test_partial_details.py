import json
from jobguard_phase1_5 import rag


def test_partial_details_explanation_keeps_score_unavailable():
    record = {'payment_required': 1, 'stipend': None, 'company_age': 'bad'}
    predictions = {'nlp': None, 'structured': {'available': False,
        'missing_fields': ['stipend'], 'invalid_fields': ['company_age']}}
    def generator(prompt):
        assert 'payment_required: 1' in prompt
        assert 'company_age: bad' not in prompt
        assert 'stipend: None' not in prompt
        return json.dumps({'observations': [{'source': 'STRUCTURED', 'quote': 'payment_required: 1',
            'interpretation': 'Verify the requested payment.'}]})
    result = rag.explain_results('', record, predictions, [], generator=generator)
    assert result['mode'] == 'llm_without_retrieval'
    assert result['quote_validation'] == 'passed'
    assert 'no structured model score was calculated' in result['summary']
    assert predictions['structured']['available'] is False


def test_partial_fallback_does_not_guess():
    result = rag.explain_results('', {'payment_required': 1}, {'nlp': None, 'structured': {
        'available': False, 'missing_fields': ['stipend'], 'invalid_fields': []}}, [], generate=False)
    assert result['mode'] == 'deterministic'
    assert 'You reported that payment is required' in result['summary']
    assert 'Unknown values were not assumed' in result['summary']
