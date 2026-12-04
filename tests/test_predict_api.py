"""Contract tests for POST /predict/nlp using a fake model, so no model files are needed.

They are skipped on branches where the route does not exist yet.
"""
import pytest
from fastapi.testclient import TestClient

import api.main as main

pytestmark = pytest.mark.skipif(
    not any(getattr(r, "path", "") == "/predict/nlp" for r in main.app.routes),
    reason="/predict/nlp is not on this branch yet",
)

client = TestClient(main.app)

FAKE_RESULT = {
    "model": "fake",
    "branch": "nlp",
    "score": 0.83,
    "threshold": 0.5,
    "flagged": True,
    "warning": "Model score, not proof of fraud.",
}


def test_returns_the_model_result_unchanged(monkeypatch):
    monkeypatch.setattr(main, "predict_nlp", lambda text, out: FAKE_RESULT)
    response = client.post("/predict/nlp", json={"description": "Earn $5000 a week, no experience"})
    assert response.status_code == 200
    body = response.json()
    assert body == FAKE_RESULT
    # The frontend relies on these keys.
    assert {"score", "threshold", "flagged"} <= body.keys()


def test_passes_the_description_text_to_the_model(monkeypatch):
    seen = {}

    def fake(text, out):
        seen["text"] = text
        return FAKE_RESULT

    monkeypatch.setattr(main, "predict_nlp", fake)
    client.post("/predict/nlp", json={"description": "hello world"})
    assert seen["text"] == "hello world"


@pytest.mark.parametrize("text", ["", "   ", "\n\t"])
def test_blank_description_is_a_400(text):
    response = client.post("/predict/nlp", json={"description": text})
    assert response.status_code == 400


def test_missing_field_is_rejected():
    assert client.post("/predict/nlp", json={}).status_code == 422


def test_missing_model_files_are_a_503(monkeypatch):
    def boom(text, out):
        raise FileNotFoundError("no model")

    monkeypatch.setattr(main, "predict_nlp", boom)
    response = client.post("/predict/nlp", json={"description": "some text here"})
    assert response.status_code == 503
