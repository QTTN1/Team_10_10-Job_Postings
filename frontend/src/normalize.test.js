// Run with: npm test   (uses Node's built-in test runner, no extra packages)
import test from "node:test";
import assert from "node:assert/strict";
import { normalizeResult, DEFAULT_WARNING } from "./normalize.js";

test("flat predict_nlp-style object", () => {
  const r = normalizeResult({ model: "logreg", branch: "nlp", score: 0.91, threshold: 0.5, flagged: true, warning: "w" });
  assert.equal(r.flagged, true);
  assert.equal(r.score, 0.91);
  assert.equal(r.warning, "w");
});

test("wrapped in an nlp key, optional RAG fields kept", () => {
  const r = normalizeResult({
    nlp: { score: 0.2, threshold: 0.5, flagged: false },
    explanation: "text",
    similar_postings: [{ title: "x", label: "fake", similarity: 0.9 }],
  });
  assert.equal(r.flagged, false);
  assert.equal(r.explanation, "text");
  assert.equal(r.similar_postings.length, 1);
  assert.equal(r.warning, DEFAULT_WARNING);
});

test("flagged derived from threshold when missing", () => {
  assert.equal(normalizeResult({ score: 0.7, threshold: 0.6 }).flagged, true);
  assert.equal(normalizeResult({ score: 0.7 }).flagged, null);
});

test("rejects responses without a score", () => {
  assert.throws(() => normalizeResult({}));
  assert.throws(() => normalizeResult(null));
  assert.throws(() => normalizeResult({ score: "high" }));
});
