// Plain-language labels for the sources the explanation cites.
// INPUT = the pasted listing, STRUCTURED = details the user entered, E1, E2... = retrieved past postings.
export const isExample = (source) => /^E\d+$/.test(String(source));

export function sourceLabel(source) {
  if (source === "INPUT") return "From your listing";
  if (source === "STRUCTURED") return "From the details you entered";
  if (isExample(source)) return `Retrieved example ${source} (a different posting, not yours)`;
  return `Source: ${source}`;
}

// The AI-written note about a retrieved example can mix it up with the submitted listing, so the page
// shows this fixed sentence for examples instead of the AI's interpretation.
export const EXAMPLE_NOTE =
  "Shown because its wording is similar to your listing. It says nothing about your listing's employer.";

export const STRUCTURED_NOTE =
  "You entered this detail. It is used as context only, and the AI's note about it is not shown because it can read more into a single detail than is there.";

// Fixed sentence to show in place of the AI's interpretation, or null when the AI text can be shown.
export function fixedNote(source) {
  if (isExample(source)) return EXAMPLE_NOTE;
  if (source === "STRUCTURED") return STRUCTURED_NOTE;
  return null;
}

export const similarityText = (value) => `${Math.round(Number(value) * 100)}% similar wording`;
