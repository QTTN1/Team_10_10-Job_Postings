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

Demo mode is ON unless `VITE_USE_MOCK=false` in `frontend/.env`. Set it to `false` once the API has `POST /predict`.
`VITE_API_URL` is the API address (default `http://localhost:8000`). Only variables starting with `VITE_` are exposed to the browser, so never put secrets in them.

## Screens
1. **Paste box:** one large box (50+ characters), a character counter, "Use example posting" and "Clear". Runs the NLP model on the description text. The helper line tells users to copy the job description from the listing (job title and company at the top are fine). The NLP model was trained on description text only, so whether a pasted title or page header shifts the score is untested; if the ML side says it matters, change the helper line in `PostingForm.jsx` to ask for the description section only.
2. **Waiting stage:** a hopping briefcase, rotating flavor text, elapsed time, a cancel button and a Reduce motion button. It does not show fake progress.
3. **Result:** flagged / not flagged, the model score with its threshold, and the model's warning text. "Not flagged" is never shown as "legitimate".
4. **Optional sections** (shown only if the API sends them, so RAG can plug in later): `explanation`, `red_flags`, `similar_postings`.
5. **Error state:** message above the form; the pasted text is kept so the user can retry.

## Look and accessibility
- Fonts: Fraunces (headings) and Manrope (body), installed from npm (`@fontsource-variable/*`), so the page makes no outside requests.
- Colors are in `src/styles.css` with their contrast ratios. Cyan and sage are decorative only (they fail contrast for text or focus outlines).
- The verdict always has words and an icon, never color alone. Buttons are large (52px+). Every control has a visible focus outline.
- Focus moves to the loading message, the result heading or the error message so keyboard and screen reader users aren't lost.
- The waiting screen has rotating flavor text (hidden from screen readers, and not real progress) and a **Reduce motion** button that stops the hopping briefcase and the text rotation. It also starts on if the device asks for reduced motion.
- To check: run Chrome DevTools > Lighthouse > Accessibility on the page, and try the whole flow using only the keyboard (Tab, Enter, Space).

## What the API needs to return
`POST /predict` with body `{ "text": "<pasted posting>" }`. The UI accepts the output of `jobguard_phase1_5.predict.predict_nlp` either flat or wrapped in an `nlp` key:
```json
{
  "model": "logistic", "score": 0.87, "threshold": 0.5, "flagged": true,
  "warning": "Model score, not proof of fraud or calibrated real-world probability.",
  "explanation": "optional text", "similar_postings": [{ "title": "...", "label": "fake", "similarity": 0.91 }]
}
```
Only `score` is strictly required (`flagged` is derived from `threshold` if missing). If the backend's request field has a different name, change `REQUEST_FIELD` in `src/api.js`. The response handling lives in `src/normalize.js`.
