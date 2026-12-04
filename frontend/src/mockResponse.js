// Fake response used while VITE_USE_MOCK is not "false". Same shape as predict_nlp's output,
// plus the optional RAG fields so the UI for them can be checked before RAG exists.
export const mockResponse = {
  model: "mock",
  branch: "nlp",
  score: 0.87,
  threshold: 0.5,
  flagged: true,
  warning: "Mock result for layout testing only. It is not a real prediction.",
  explanation:
    "Placeholder explanation. Real text appears here once the explanation step is connected.",
  similar_postings: [
    { title: "Data Entry Intern (Remote)", label: "fake", similarity: 0.91 },
    { title: "Marketing Assistant", label: "real", similarity: 0.74 },
  ],
};
