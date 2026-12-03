import { mockResponse } from "./mockResponse.js";
import { normalizeResult } from "./normalize.js";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";
// Mock mode is ON unless VITE_USE_MOCK is exactly "false".
const USE_MOCK = import.meta.env.VITE_USE_MOCK !== "false";
// If the backend names the request field differently (e.g. "description"), change it here only.
const REQUEST_FIELD = "text";

const sleep = (ms, signal) =>
  new Promise((resolve, reject) => {
    const t = setTimeout(resolve, ms);
    signal?.addEventListener("abort", () => {
      clearTimeout(t);
      reject(new DOMException("Aborted", "AbortError"));
    });
  });

/** Send the pasted posting for analysis. Resolves to the normalized result (see normalize.js). */
export async function predictPosting(text, signal) {
  if (USE_MOCK) {
    await sleep(2500, signal); // pretend the model is thinking
    return normalizeResult(mockResponse);
  }

  let res;
  try {
    res = await fetch(`${API_URL}/predict`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ [REQUEST_FIELD]: text }),
      signal,
    });
  } catch (err) {
    if (err.name === "AbortError") throw err;
    throw new Error("Could not reach the server. Check that the API is running and try again.");
  }
  if (!res.ok) {
    throw new Error(`The server returned an error (${res.status}). Please try again.`);
  }
  return normalizeResult(await res.json());
}

export const isMockMode = USE_MOCK;
