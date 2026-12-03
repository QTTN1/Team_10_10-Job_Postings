import { useEffect, useRef, useState } from "react";
import PostingForm from "./components/PostingForm.jsx";
import LoadingStage from "./components/LoadingStage.jsx";
import ResultPanel from "./components/ResultPanel.jsx";
import { predictPosting, isMockMode } from "./api.js";

// status: "idle" | "loading" | "done" | "error"
export default function App() {
  const [status, setStatus] = useState("idle");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [draft, setDraft] = useState(""); // keeps the pasted text if the user goes back or hits an error
  const [movedOn, setMovedOn] = useState(false); // true after the first submit, so we can manage focus
  const controller = useRef(null);
  const errorRef = useRef(null);

  // Move keyboard focus to the error message so screen reader and keyboard users notice it.
  useEffect(() => {
    if (status === "error") errorRef.current?.focus();
  }, [status]);

  async function handleSubmit(text) {
    controller.current = new AbortController();
    setDraft(text);
    setMovedOn(true);
    setStatus("loading");
    setError("");
    try {
      const data = await predictPosting(text, controller.current.signal);
      setResult(data);
      setStatus("done");
    } catch (err) {
      if (err.name === "AbortError") {
        setStatus("idle");
        return;
      }
      setError(err.message || "Something went wrong. Please try again.");
      setStatus("error");
    }
  }

  const handleCancel = () => controller.current?.abort();

  function reset() {
    setResult(null);
    setError("");
    setStatus("idle");
  }

  return (
    <>
      <div className="accent-bar" aria-hidden="true" />
      <main className="container">
        <header>
          <h1>JobGuard</h1>
          <p className="subtitle">Paste a job listing to check it for signs of fraud.</p>
          {isMockMode && (
            <p className="note" role="note">
              Demo mode: results are placeholders, not real predictions.
            </p>
          )}
        </header>

        {(status === "idle" || status === "error") && (
          <>
            {status === "error" && (
              <div className="error" role="alert" tabIndex={-1} ref={errorRef}>
                <strong>Something went wrong.</strong> {error}
              </div>
            )}
            <PostingForm initialText={draft} focusOnMount={movedOn && status === "idle"} onSubmit={handleSubmit} />
          </>
        )}

        {status === "loading" && <LoadingStage onCancel={handleCancel} />}

        {status === "done" && <ResultPanel result={result} onReset={reset} />}

        <footer>
          Results are automated estimates, not a guarantee. When in doubt, verify the company
          independently, and never pay to apply for a job.
        </footer>
      </main>
    </>
  );
}
