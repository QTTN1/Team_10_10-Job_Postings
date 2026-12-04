import test from "node:test";
import assert from "node:assert/strict";
import { normalizeResult, DEFAULT_WARNING } from "./normalize.js";
import { mockResponse } from "./mockResponse.js";
import { EXAMPLE_POSTING } from "./examplePosting.js";

// These mirror MIN_CHARS / MAX_CHARS in components/PostingForm.jsx.
const MIN_CHARS = 50;
const MAX_CHARS = 20000;

test("the example listing fits the form's length limits", () => {
  assert.ok(EXAMPLE_POSTING.trim().length >= MIN_CHARS);
  assert.ok(EXAMPLE_POSTING.length <= MAX_CHARS);
});

test("the example listing is description-only (no title or header lines)", () => {
  assert.doesNotMatch(EXAMPLE_POSTING, /^\s*(job title|title)\s*:/im);
});

test("the mock response normalizes and keeps its optional sections", () => {
  const r = normalizeResult(mockResponse);
  assert.equal(r.flagged, true);
  assert.equal(r.similar_postings.length, mockResponse.similar_postings.length);
  assert.ok(r.explanation);
});

test("a score exactly at the threshold counts as flagged", () => {
  assert.equal(normalizeResult({ score: 0.5, threshold: 0.5 }).flagged, true);
  assert.equal(normalizeResult({ score: 0.49, threshold: 0.5 }).flagged, false);
});

test("an explicit flagged value wins over the threshold", () => {
  assert.equal(normalizeResult({ score: 0.9, threshold: 0.5, flagged: false }).flagged, false);
});

test("NaN scores and non-array extras are handled", () => {
  assert.throws(() => normalizeResult({ score: NaN }));
  const r = normalizeResult({ score: 0.3, red_flags: "nope", similar_postings: null });
  assert.deepEqual(r.red_flags, []);
  assert.deepEqual(r.similar_postings, []);
});

test("an empty warning falls back to the default caution", () => {
  assert.equal(normalizeResult({ score: 0.3, warning: "" }).warning, DEFAULT_WARNING);
});
