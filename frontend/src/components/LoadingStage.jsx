import { useEffect, useRef, useState } from "react";

// Playful flavor text so people know the page is alive. It is decorative only and does not describe
// real progress. It is hidden from screen readers so it doesn't interrupt them every few seconds.
const MESSAGES = [
  "Fighting off fake listings...",
  "Reading every line, even the fine print...",
  "Hunting for too-good-to-be-true pay...",
  "Checking for requests to pay up front...",
  "Counting the exclamation points...",
  "Good scam-spotting takes a moment...",
  "Comparing it with postings we already know about...",
  "Checking whether the pay adds up...",
  "Looking for vague duties and big promises...",
  "Reading between the lines...",
  "Asking: would a real employer say this?",
  "Still thinking it through carefully...",
];
const ROTATE_MS = 5000;
const STORAGE_KEY = "jobguard-reduce-motion";

function initialReduceMotion() {
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved !== null) return saved === "true";
  } catch {
    /* storage unavailable: fall through */
  }
  return window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false;
}

export default function LoadingStage({ onCancel }) {
  const [seconds, setSeconds] = useState(0);
  // Start at a random message so repeat visits don't always open with the same line.
  const [index, setIndex] = useState(() => Math.floor(Math.random() * MESSAGES.length));
  const [reduceMotion, setReduceMotion] = useState(initialReduceMotion);
  const headingRef = useRef(null);

  // Put keyboard focus here so screen reader users hear that something is happening.
  useEffect(() => {
    headingRef.current?.focus();
  }, []);

  useEffect(() => {
    const id = setInterval(() => setSeconds((s) => s + 1), 1000);
    return () => clearInterval(id);
  }, []);

  // Rotating text stops completely when "Reduce motion" is on.
  useEffect(() => {
    if (reduceMotion) return undefined;
    const id = setInterval(() => setIndex((i) => (i + 1) % MESSAGES.length), ROTATE_MS);
    return () => clearInterval(id);
  }, [reduceMotion]);

  function toggleMotion() {
    const next = !reduceMotion;
    setReduceMotion(next);
    try {
      localStorage.setItem(STORAGE_KEY, String(next));
    } catch {
      /* ignore */
    }
  }

  return (
    <div className={`card loading${reduceMotion ? " reduce-motion" : ""}`}>
      {/* Decorative briefcase that hops while we wait. Still when "Reduce motion" is on. */}
      <svg className="briefcase" width="88" height="88" viewBox="0 0 64 64" aria-hidden="true" focusable="false">
        <ellipse className="briefcase-shadow" cx="32" cy="60" rx="18" ry="2.5" fill="#a3b18a" />
        <g className="briefcase-body">
          <path d="M23 22V13h18v9" fill="none" stroke="#6d1a36" strokeWidth="4" strokeLinecap="butt" strokeLinejoin="miter" />
          <rect x="6" y="20" width="52" height="36" rx="0" fill="#6d1a36" />
          <rect x="6" y="34" width="52" height="3" fill="#f4efe6" />
          <rect x="27" y="30" width="10" height="11" rx="0" fill="#f4efe6" />
        </g>
      </svg>
      <h2 tabIndex={-1} ref={headingRef}>Analyzing your listing...</h2>
      <p className="flavor" aria-hidden="true" key={index}>
        {MESSAGES[index]}
      </p>
      <p className="hint">
        This can take up to 3 minutes. <span aria-hidden="true">Elapsed: {seconds}s</span>
      </p>
      {/* Announced once to assistive tech if the wait gets long. */}
      <div role="status" className="sr-only">
        {seconds >= 30 ? "Still working. Longer listings, and the first request after startup, take more time." : ""}
      </div>
      {seconds >= 30 && <p className="hint" aria-hidden="true">Still working. Longer listings, and the first request after startup, take more time.</p>}

      <div className="actions center">
        <button type="button" className="btn btn-secondary" onClick={onCancel}>Cancel</button>
        <button type="button" className="btn btn-secondary" aria-pressed={reduceMotion} onClick={toggleMotion}>
          Reduce motion: {reduceMotion ? "On" : "Off"}
        </button>
      </div>
    </div>
  );
}
