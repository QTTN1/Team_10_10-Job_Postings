"""The smoke test's response checker, tested without a running server."""
from scripts.smoke_test import validate_assessment

GOOD = {
    "predictions": {"nlp": {"score": 0.8, "threshold": 0.5, "flagged": True}},
    "explanation": {"summary": "nlp: 0.800 (threshold 0.500), flagged.", "mode": "deterministic"},
    "evidence": [],
}


def test_a_complete_assessment_has_no_problems():
    assert validate_assessment(GOOD) == []


def test_missing_nlp_prediction_is_reported():
    assert validate_assessment({"predictions": {"nlp": None}}) == ["no NLP prediction in the response"]


def test_out_of_range_score_is_reported():
    bad = {**GOOD, "predictions": {"nlp": {"score": 1.7, "threshold": 0.5, "flagged": True}}}
    assert any("score" in problem for problem in validate_assessment(bad))


def test_missing_explanation_and_evidence_are_reported():
    bad = {"predictions": GOOD["predictions"], "explanation": None, "evidence": None}
    problems = validate_assessment(bad)
    assert any("explanation" in p for p in problems)
    assert any("evidence" in p for p in problems)
