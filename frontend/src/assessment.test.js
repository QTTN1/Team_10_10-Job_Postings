import test from "node:test";
import assert from "node:assert/strict";
import { createAssessor } from "./api.js";
import { normalizeAssessment } from "./normalize.js";

const nlp = { score: 0.9, threshold: 0.6, flagged: true, model: "tfidf_logistic" };
const structured = { available: true, score: 0.4, threshold: 0.59, flagged: false, model: "logistic" };
const evidence = [{ evidence_id: "E1", text: "Historical example", historical_label: 0, similarity: 0.5 }];
const explanation = { mode: "rag", summary: "Separate scores", observations: [{ source: "E1", quote: "Historical example", interpretation: "Similar wording" }] };

test("text only assessment", () => {
  const result = normalizeAssessment({ predictions: { nlp, structured: null }, evidence, explanation });
  assert.equal(result.predictions.nlp.score, 0.9);
  assert.equal(result.predictions.structured, null);
  assert.deepEqual(result.evidence, evidence);
  assert.deepEqual(result.explanation, explanation);
});
test("structured only assessment", () => {
  const result = normalizeAssessment({ predictions: { nlp: null, structured } });
  assert.equal(result.predictions.structured.score, 0.4);
  assert.equal(result.predictions.nlp, null);
});
test("combined request preserves independent scores", async () => {
  const input = { description: "Test", record: { company_age: 2 } };
  const assess = createAssessor({ fetchImpl: async (url, options) => {
    assert.equal(url, "/assess");
    assert.deepEqual(JSON.parse(options.body), input);
    return { ok: true, json: async () => ({ predictions: { nlp, structured }, evidence, explanation }) };
  }});
  const result = await assess(input);
  assert.equal(result.predictions.nlp.flagged, true);
  assert.equal(result.predictions.structured.flagged, false);
});
test("missing structured fields are not treated as a negative prediction", () => {
  const result = normalizeAssessment({ predictions: { nlp, structured: { available: false, missing_fields: ["stipend"] } } });
  assert.equal(result.predictions.structured.available, false);
  assert.deepEqual(result.predictions.structured.missing_fields, ["stipend"]);
});
test("missing artifacts reported as an error", async () => {
  const assess = createAssessor({ fetchImpl: async () => ({ ok: false, status: 503 }) });
  await assert.rejects(assess({ description: "Test" }), /vector index/);
});
