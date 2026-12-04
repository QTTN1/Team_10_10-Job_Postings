import test from "node:test";
import assert from "node:assert/strict";
import { createPredictor, messageForStatus } from "./api.js";

const okJson = (data) => ({ ok: true, status: 200, json: async () => data });
const failing = (status) => ({ ok: false, status, json: async () => ({}) });

test("messages are plain language for 400, 503 and other errors", () => {
  assert.match(messageForStatus(400), /paste a job description/i);
  assert.match(messageForStatus(503), /isn't available/i);
  assert.match(messageForStatus(500), /500/);
});

test("real mode posts { description } to /predict/nlp and normalizes the reply", async () => {
  let seen;
  const predict = createPredictor({
    useMock: false,
    apiUrl: "",
    fetchImpl: async (url, init) => {
      seen = { url, init };
      return okJson({ model: "m", score: 0.8, threshold: 0.5, flagged: true });
    },
  });
  const result = await predict("some description");
  assert.equal(seen.url, "/predict/nlp");
  assert.equal(seen.init.method, "POST");
  assert.deepEqual(JSON.parse(seen.init.body), { description: "some description" });
  assert.equal(result.flagged, true);
  assert.equal(result.score, 0.8);
});

test("an API base URL is prefixed to the route", async () => {
  let url;
  const predict = createPredictor({
    useMock: false,
    apiUrl: "http://api.test",
    fetchImpl: async (u) => ((url = u), okJson({ score: 0.1 })),
  });
  await predict("x");
  assert.equal(url, "http://api.test/predict/nlp");
});

test("HTTP errors become friendly messages", async () => {
  for (const [status, pattern] of [[400, /paste a job description/i], [503, /isn't available/i], [500, /500/]]) {
    const predict = createPredictor({ useMock: false, fetchImpl: async () => failing(status) });
    await assert.rejects(() => predict("x"), pattern);
  }
});

test("a network failure says the server could not be reached", async () => {
  const predict = createPredictor({
    useMock: false,
    fetchImpl: async () => {
      throw new TypeError("Failed to fetch");
    },
  });
  await assert.rejects(() => predict("x"), /could not reach the server/i);
});

test("an aborted request is rethrown as AbortError, not turned into a message", async () => {
  const predict = createPredictor({
    useMock: false,
    fetchImpl: async () => {
      throw new DOMException("Aborted", "AbortError");
    },
  });
  await assert.rejects(() => predict("x"), (err) => err.name === "AbortError");
});

test("a reply without a score is rejected", async () => {
  const predict = createPredictor({ useMock: false, fetchImpl: async () => okJson({ message: "hi" }) });
  await assert.rejects(() => predict("x"), /missing a model score/i);
});

test("mock mode never calls fetch and returns a normalized sample", async () => {
  const predict = createPredictor({
    useMock: true,
    mockDelayMs: 0,
    fetchImpl: async () => assert.fail("fetch must not be called in mock mode"),
  });
  const result = await predict("x");
  assert.equal(result.model, "mock");
  assert.equal(typeof result.score, "number");
});
