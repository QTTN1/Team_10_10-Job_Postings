// Turns whatever the API returns into one shape the UI understands.
// Accepts either { nlp: {...} } or a flat { score, threshold, flagged, ... } object, which matches
// what jobguard_phase1_5.predict.predict_nlp returns. Optional RAG fields are passed through if present.
// Pure function with no browser APIs, so it can be tested with `npm test`.
export const DEFAULT_WARNING =
  "Model score, not proof of fraud or a calibrated real-world probability.";

export function normalizeResult(data) {
  const src = data && typeof data === "object" ? (data.nlp ?? data) : null;
  if (!src || typeof src.score !== "number" || Number.isNaN(src.score)) {
    throw new Error("The server's response was missing a model score. Please try again.");
  }
  const threshold = typeof src.threshold === "number" ? src.threshold : null;
  const flagged =
    typeof src.flagged === "boolean"
      ? src.flagged
      : threshold !== null
        ? src.score >= threshold
        : null; // unknown: show as "Unclear" rather than guessing

  return {
    flagged,
    score: src.score,
    threshold,
    model: src.model ?? null,
    warning: src.warning || DEFAULT_WARNING,
    // Optional pieces that may arrive once RAG is connected:
    explanation: data.explanation ?? src.explanation ?? null,
    red_flags: Array.isArray(data.red_flags) ? data.red_flags : [],
    similar_postings: Array.isArray(data.similar_postings) ? data.similar_postings : [],
  };
}
