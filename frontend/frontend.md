# Frontend (React + Vite)

Paste-a-posting web app. Runs standalone in **demo mode** (placeholder results), so it works before the API is connected.

## Run

```bash
cd frontend
cp .env.example .env     # PowerShell: Copy-Item .env.example .env
npm install
npm run dev              # http://localhost:3000
npm test                 # unit tests for the response handling (no extra packages)
```

Or with Docker, from the repo root: `docker compose up --build frontend`.

Demo mode is ON unless `VITE_USE_MOCK=false` in `frontend/.env`. Set it to `false` to use the real API (`POST /predict/nlp`).
`VITE_API_URL` is normally left empty: the dev server forwards `/predict/*` to the API (`localhost:8000`, or the `api` service in Docker via `VITE_PROXY_TARGET`), so no CORS setup is needed. Only variables starting with `VITE_` are exposed to the browser, so never put secrets in them.

## Screens

1. **Paste box:** one large box (50+ characters), a character counter, "Use example listing" and "Clear". Runs the NLP model on the description text. The helper line asks users to paste only the job description and to leave out the title, company name and page header, because the model was trained on descriptions alone and adding the title changed a test score from 0.41 (not flagged) to 0.83 (flagged).
2. **Waiting stage:** a hopping briefcase, rotating flavor text, elapsed time, a cancel button and a Reduce motion button. It does not show fake progress.
3. **Result:** flagged / not flagged, the model score with its threshold, and the model's warning text. "Not flagged" is never shown as "legitimate".
4. **Optional sections** (shown only if the API sends them, so RAG can plug in later): `explanation`, `red_flags`, `similar_postings`.
5. **Error state:** message above the form; the pasted text is kept so the user can retry.

## Look and accessibility

- Fonts: Fraunces (headings) and Manrope (body), installed from npm (`@fontsource-variable/*`), so the page makes no outside requests.
- Colors are in `src/styles.css` with their contrast ratios. Cyan and sage are decorative only (they fail contrast for text or focus outlines).
- The verdict always has words and an icon, never color alone. Buttons are large (52px+). Every control has a visible focus outline.
- Focus moves to the loading message, the result heading or the error message so keyboard and screen reader users aren't lost.
- The waiting screen has rotating flavor text (hidden from screen readers, and not real progress) and a reduce motion button that stops the hopping briefcase and the text rotation. It also starts on if the device asks for reduced motion.
- To check: run Chrome DevTools > Lighthouse > Accessibility on the page, and try the whole flow using only the keyboard (Tab, Enter, Space).

## What the API needs to return

`POST /predict/nlp` with body `{ "description": "<pasted description>" }` (FastAPI, `api/main.py`). Errors: 400 if the description is empty, 503 if the model files aren't found. The response is the output of `jobguard_phase1_5.predict.predict_nlp`:

```json
{
  "model": "logistic", "branch": "nlp", "score": 0.87, "threshold": 0.5, "flagged": true,
  "warning": "Model score, not proof of fraud or calibrated real-world probability."
}
```

Only `score` is strictly required (`flagged` is derived from `threshold` if missing). Optional extras (`explanation`, `red_flags`, `similar_postings`) show if the API adds them later. If the route or field name changes, edit `ENDPOINT` and `REQUEST_FIELD` in `src/api.js`. The response handling lives in `src/normalize.js`.
