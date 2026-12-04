import test from "node:test";
import assert from "node:assert/strict";
import { isExample, sourceLabel, similarityText, fixedNote, EXAMPLE_NOTE, STRUCTURED_NOTE } from "./sourceLabels.js";

test("retrieved examples are recognised and labelled as other postings", () => {
  assert.equal(isExample("E4"), true);
  assert.equal(isExample("INPUT"), false);
  assert.match(sourceLabel("E4"), /different posting, not yours/);
});

test("the pasted listing and entered details get plain labels", () => {
  assert.equal(sourceLabel("INPUT"), "From your listing");
  assert.equal(sourceLabel("STRUCTURED"), "From the details you entered");
});

test("similarity is shown as a percentage without technical wording", () => {
  assert.equal(similarityText(0.704), "70% similar wording");
  assert.doesNotMatch(similarityText(0.7), /cosine/i);
});

test("the fixed note never claims anything about the submitted employer", () => {
  assert.match(EXAMPLE_NOTE, /says nothing about your listing/);
});

test("AI notes are replaced for examples and entered details, but not for the listing itself", () => {
  assert.equal(fixedNote("E2"), EXAMPLE_NOTE);
  assert.equal(fixedNote("STRUCTURED"), STRUCTURED_NOTE);
  assert.equal(fixedNote("INPUT"), null);
});
