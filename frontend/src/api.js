import { mockResponse } from "./mockResponse.js";
import { normalizeResult, normalizeAssessment } from "./normalize.js";

// Empty by default: requests go to the same address as the page (for example /predict/nlp) and the Vite
// dev server (or the one-container server) handles them. That avoids browser CORS errors.
const API_URL = import.meta.env?.VITE_API_URL || "";
// Mock mode is ON unless VITE_USE_MOCK is exactly "false".
const USE_MOCK = import.meta.env?.VITE_USE_MOCK !== "false";
// Matches the FastAPI route: POST /predict/nlp with body { "description": "..." }
const ENDPOINT = "/predict/nlp";
const REQUEST_FIELD = "description";

const sleep = (ms, signal) =>
  new Promise((resolve, reject) => {
    const t = setTimeout(resolve, ms);
    signal?.addEventListener("abort", () => {
      clearTimeout(t);
      reject(new DOMException("Aborted", "AbortError"));
    });
  });

export function messageForStatus(status) {
  if (status === 400) return "Please paste a job description to analyze.";
  if (status === 503) return "The prediction model isn't available on the server right now. Please try again later.";
  return `The server returned an error (${status}). Please try again.`;
}

/** Builds the function the UI calls. Options exist so tests can swap in a fake fetch. */
export function createPredictor({
  useMock,
  apiUrl = "",
  fetchImpl = (...args) => fetch(...args),
  mockDelayMs = 2500,
} = {}) {
  return async function predictPosting(text, signal) {
    if (useMock) {
      await sleep(mockDelayMs, signal); // pretend the model is thinking
      return normalizeResult(mockResponse);
    }

    let res;
    try {
      res = await fetchImpl(`${apiUrl}${ENDPOINT}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ [REQUEST_FIELD]: text }),
        signal,
      });
    } catch (err) {
      if (err.name === "AbortError") throw err;
      throw new Error("Could not reach the server. Check that the API is running and try again.");
    }
    if (!res.ok) throw new Error(messageForStatus(res.status));
    return normalizeResult(await res.json());
  };
}

/** Send the pasted description for analysis. Resolves to the normalized result (see normalize.js). */
export const predictPosting = createPredictor({ useMock: USE_MOCK, apiUrl: API_URL });

export const isMockMode = USE_MOCK;

// Keep the original predictor for demo mode and existing API clients.
export function createAssessor({ apiUrl = "", fetchImpl = (...args) => fetch(...args) } = {}) {
  return async function assessPosting(input, signal) {
    let res;
    try {
      res = await fetchImpl(`${apiUrl}/assess`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(input),
        signal,
      });
    } catch (err) {
      if (err.name === "AbortError") throw err;
      throw new Error("Could not reach the assessment server. Check that the API is running.");
    }
    if (!res.ok) {
      if (res.status === 400 || res.status === 422) throw new Error("Invalid assessment input or incompatible saved artifacts.");
      if (res.status === 503) throw new Error("Required model or vector index is not available.");
      throw new Error(messageForStatus(res.status));
    }
    return normalizeAssessment(await res.json());
  };
}

export const assessPosting = createAssessor({ apiUrl: API_URL });
