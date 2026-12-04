import test from "node:test";
import assert from "node:assert/strict";
import { structuredInput, FIELDS, NUMERIC_FIELDS } from "./structuredInput.js";
test("unknown details are omitted without turning them into zero", () => {
  assert.deepEqual(structuredInput({ stipend: "", company_age: null, payment_required: "0", website_available: "1" }),
    { record: { payment_required: 0, website_available: 1 }, invalid: [] });
});
test("all blank details yield null", () => {
  assert.deepEqual(structuredInput({ payment_required: "", industry: "   " }), { record: null, invalid: [] });
});
test("invalid details are identified", () => {
  assert.deepEqual(structuredInput({ payment_required: "2", stipend: "bad", company_age: "-1" }).invalid.sort(), ["company_age", "payment_required", "stipend"]);
});
test("complete record retains all eighteen fields", () => {
  const input = Object.fromEntries(FIELDS.map(k => [k, NUMERIC_FIELDS.includes(k) ? "1" : "example"]));
  assert.equal(Object.keys(structuredInput(input).record).length, 18);
});
