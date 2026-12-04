# JobGuard phase 6 — local RAG and both model pipelines

This is an additive module. It does not replace `predict.py`, `modeling.py`, the original data, trained artifacts, SQL, root README, API, frontend, Docker, CI or Airflow files. It does not train classifiers, upload vectors to Supabase, or use Ciera's model artifacts. Run from the repository root in the existing `.venv-jobguard` environment. The live branch was not accessible during construction; interfaces were checked against the prior package source and preparation code, not the current checkout. Verify locally before merging.

## 1. Dependencies and existing inputs

```bash
python -m pip freeze > /tmp/jobguard-before-rag.txt
python -m pip install -r jobguard_phase1_5/rag_requirements.txt
python -m pip check
python -m pytest -q jobguard_phase1_5/rag_tests
```

The extra requirements target the existing Python 3.9 environment; install resolves compatible PyTorch and Hugging Face dependencies. Do not upgrade the existing scikit-learn environment unnecessarily. Stop if dependency resolution fails. A first embedding run downloads pretrained weights (roughly 90 MB of model weights, plus dependencies/cache); subsequent runs reuse the cache. CPU execution is supported, including without a GPU. No paid service or key is required. Review model/dataset licenses. For reproducibility, record resolved versions and the downloaded model revision after a successful run. Do not commit caches or local artifacts.

Required existing files under `jobguard_phase1_5/output/`:

- `clean/nlp_training.parquet`: historical `posting_id`, `description_clean`, `fraudulent`, `title`.
- `models/nlp/splits.csv`: original training/validation/test assignments, `posting_id,split`.
- `models/nlp/metrics.json` and its selected `.joblib` artifact (your validated TF-IDF Logistic Regression model, if unchanged).
- `experiments/extended/models/structured/metrics.json` and selected `.joblib` (extended model).
- `clean/internships_training.parquet` for the structured smoke test only.

If a file is absent, locate the original artifact; do not automatically rerun training or merge unrelated branches. `--out /path/to/output` can point to the matching existing artifact directory. The extended adapter reads the selected model name and the fitted pipeline's input schema (or artifact feature list if absent), checks the expected 18 fields, and uses the saved threshold. It requires the original baseline fields plus `payment_required`, `registration_fee`, `grammatical_errors`, `verification_status`. It rejects missing or nonfinite numeric input rather than inventing values. The original baseline inference remains available separately. Existing saved sklearn models must be trusted and version compatible.

## 2. Check the extended structured model before building embeddings

```bash
python -m jobguard_phase1_5.rag fields
python -m jobguard_phase1_5.rag_evaluation --structured-smoke
```

The smoke test reads one complete historical structured record and predicts with the actual extended artifact. It is not a new performance estimate. It tests structured-only behavior without loading NLP embeddings. The API can use `predict_extended(record, out)` instead of the original baseline adapter after team review.

## 3. Build and verify retrieval

```bash
python -m jobguard_phase1_5.rag build
python -m jobguard_phase1_5.rag check
```

Reads existing Parquet and split CSV; no new preprocessing output or data copies except the necessary retrieval index. Checks unique IDs, exact split membership, binary historical labels, and that identical descriptions do not cross split boundaries. Indexes **training records only**, not validation/test or new public postings. Splits are not regenerated. 100-word passages with 20-word overlap approximate the embedding model's 256-token limit; unusually token-dense passages may truncate. MiniLM outputs 384-dimensional vectors; normalized NumPy vectors allow exact cosine search. For each query passage the algorithm compares all indexed passages, ranks using maximum cosine, and returns at most one passage per posting. Similarity is not fraud risk; low similarity results are still nearest examples, not necessarily relevant. No new vector database is necessary for this corpus. `output/rag/index.npz` stores vectors, historical passage metadata, input hashes and manifest together, written atomically. Rebuild only when historical NLP data or splits change; keep daily public ingestion independent. If the embedding model revision changes, rebuild as well; hashes identify data/splits, not model weights. Avoid concurrent artifact writers. There is no crosswalk from structured to text posting IDs.

```bash
python -m jobguard_phase1_5.rag assess --text "Applicants must pay a registration fee before starting." --no-llm
```

This confirms your existing selected NLP classifier and real retrieval work together without a generator. Output includes independent predictions, evidence IDs, historical labels, cosine scores and a deterministic explanation. It is explicitly not a completed LLM explanation.

## 4. Free local LLM

Install Ollama from https://ollama.com/download (Mac hardware/OS compatibility must be checked). Open the local Ollama app or start `ollama serve` if the service is not running. In a terminal:

```bash
ollama pull qwen2.5:3b
ollama list
python -m jobguard_phase1_5.rag assess --text "Applicants must pay a registration fee before starting."
```

The quantized model download requires additional disk/RAM. The code uses the local `/api/generate` endpoint with JSON output, no cloud API or key. By default it uses `127.0.0.1:11434`; Docker Desktop can explicitly use `JOBGUARD_OLLAMA_URL=http://host.docker.internal:11434` if the host service is accessible. For a private Compose service, use `http://ollama:11434`. Do not expose Ollama publicly. For fully offline runs, cache both models before disconnecting. The system prompts the generator to treat submitted and retrieved text as untrusted, uses exact normalized-text quotes and checks evidence IDs, and requires at least one observation from each available source category (input text, structured fields, historical evidence). It never changes scores or thresholds. A failed request or invalid output is explicitly marked `deterministic`, not a successful RAG response. A valid quote is not proof of interpretation correctness, causal feature attribution, or immunity to prompt injection. Historical labels are dataset annotations; never use a retrieved label as the submitted posting's true label.

## 5. Evaluate and review

```bash
python -m jobguard_phase1_5.rag_evaluation --per-class 10 --generate 4
```

Fixed seed 42, 10 validation postings per class (or fewer if unavailable), five distinct historical neighbors per query. Only four calls to the local LLM. Results are in `output/rag/validation_evaluation.json` and `validation_manual_review.csv`. Review the actual evidence and interpretations, including INPUT/STRUCTURED observations in the JSON output when relevant. Mark the CSV relevance column 0/1, and for generated observations judge whether the interpretation is supported by the cited text (0/1); leave not-reviewed or not-generated entries blank. Record relevance precision as relevant passages / reviewed passages, and groundedness as supported observations / reviewed observations. Quote-validation counts and average cosine are automatic diagnostics; historical-label agreement is not relevance or classifier accuracy. Record sample sizes and failure reasons. Do not report unreviewed values as measured. After deciding on the retrieval settings using validation, optionally run `--split test --per-class 10 --generate 4` once for held-out review, without tuning on it. Tests include fake embeddings/generator and synthetic structured artifacts; those cannot certify real model quality.

Use an authorized, complete structured JSON record for combined inference:

```bash
python -m jobguard_phase1_5.rag assess --record /path/to/structured_record.json
python -m jobguard_phase1_5.rag assess --text "Actual job description" --record /path/to/structured_record.json
```

Use `rag fields` for the real schema; do not fill missing fields with made-up values. The two commands require a JSON record supplied by the user; they do not join historical datasets. Structured-only output has no text retrieval. Both-input output has separate scores and a shared explanation. For a real demonstration, use values from the same submitted job or clearly mark a synthetic integration fixture; never imply unrelated historical rows match. Test an incomplete record as well. Check that `explanation.mode` is `rag` for the text or combined case, and `llm_without_retrieval` for a successful structured-only generation. Check returned citations manually.

## 6. Handoff to teammate (not an automatic edit)

The existing `POST /predict/nlp` can continue to call `predict_nlp`. The current `POST /predict/structured` calls the baseline; coordinate switching to `predict_extended` for the extended model (or exposing a distinct endpoint) and update the form to collect the required fields. Preserve its missing-field behavior. Add a separate endpoint for the shared assessment, using the existing `model_dir`. Example for the teammate to integrate only after merging this module:

```python
from typing import Optional
from jobguard_phase1_5.rag import assess_job, predict_extended

class AssessmentRequest(BaseModel):
    description: Optional[str] = None
    record: Optional[dict] = None

@app.post('/assess')
def assessment(job: AssessmentRequest):
    try:
        return assess_job(job.description, job.record, model_dir)
    except FileNotFoundError:
        raise HTTPException(status_code=503, detail='Required model or retrieval artifact is missing')
    except ValueError:
        raise HTTPException(status_code=400, detail='Invalid input or incompatible model/index; check server logs')
```

For final API integration distinguish server artifact/configuration failures (503) from user input failures (400); the compact example groups ValueErrors temporarily. Log internal errors server-side without credentials or submitted text. Test NLP-only, structured-only, combined, missing fields, invalid input, absent artifacts and local LLM unavailable. Generation fallback keeps the predictions and evidence visible. Render output as untrusted plain text. Do not let the frontend call the LLM or access database credentials. Do not make `/health/db` a prerequisite for inference. API service needs local model/index artifacts and RAG requirements installed; coordinate mounting the existing output directory and model cache, and reaching Ollama locally. Separate CI tests should use mocks, not download weights. No edits to teammate branches are included here.

Airflow daily public workflow remains text-only batch prediction and local storage; it does not need to regenerate embeddings or invoke the LLM for every posting. Manual historical retraining should regenerate the RAG index after updated NLP splits, with mutually exclusive writers. Supabase remains read-only under the current storage decision. Docker and frontend integration require the team's final testing.

## 7. Final test and commit

```bash
python -m pytest -q jobguard_phase1_5/tests jobguard_phase1_5/db_tests jobguard_phase1_5/rag_tests
```

Add only `rag.py`, `rag_evaluation.py`, `rag_requirements.txt`, `rag_tests/test_rag.py`, `RAG_SETUP.md`, and `RAG_REPORT.md`. Do not stage `output/`, `.env`, downloaded weights or model caches. Update the existing package README with a link to this setup and actual results after verification. Do not claim final RAG evaluation or API integration until the real runs succeed.
