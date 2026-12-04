# ML, NLP and RAG — report section draft

## Independent prediction pipelines

JobGuard maintains two independent data and model pipelines. The structured workflow uses the labeled internship data and numerical/categorical features. A separate baseline experiment compares Logistic Regression and Random Forest; the extended experiment adds payment-required, registration fee, grammatical-error and verification-status features. The 100,000-row experiments use grouped train/validation/test splits, validation average precision for model selection and validation F1 for decision thresholds. The small 2,000-row jobs dataset is retained in the canonical data layer; it is not combined with the internship training feature matrix. Potentially target-derived `fraud_score` and ambiguous engineered scores are excluded; synthetic data and label-generation mechanisms remain limitations.

The text workflow uses 17,879 cleaned historical labeled postings. TF-IDF unigram/bigram features feed Logistic Regression and a feed-forward MLP; the MLP is not an LSTM/transformer. Exact normalized descriptions are grouped to avoid duplicate leakage across splits. Class weighting and training-only oversampling address class imbalance in the respective models. New public jobs have unknown ground truth and are scored, not used as supervised labels. Model scores are not calibrated real-world fraud probabilities.

Previously recorded test results (rounded, selected using validation AP):

| Pipeline | Model | AP | ROC-AUC | Fraud F1 | Accuracy |
|---|---|---:|---:|---:|---:|
| Structured baseline | Logistic Regression | .458 | .726 | .471 | .694 |
| Structured extended | Logistic Regression | .651 | .830 | .592 | .812 |
| NLP | TF-IDF + Logistic Regression | .766 | .926 | .722 | .975 |

Source: existing package README/recorded metrics; use `results/metrics/` to verify in the final report. These results do not establish real-world fraud performance, and performance across the two different datasets is not directly comparable. Near duplicates and distribution shift remain limitations. The RAG implementation does not retrain or replace these classifiers; it adds an extended-model inference adapter and calls the existing selected NLP prediction function. Ciera's independent models are not used by the new module.

## Retrieval-augmented explanations

The implemented design uses Sentence Transformers `all-MiniLM-L6-v2` for dense semantic embeddings of overlapping historical text passages. It uses the original NLP classifier training split as the retrieval corpus and rejects split mismatches and cross-split exact duplicate descriptions. Validation and test postings and unlabeled public postings are excluded from the index. NumPy stores normalized vectors and aligned evidence metadata in a local atomic artifact, with data/split SHA-256 checks. Cosine search selects the highest-similarity passage per historical posting. This is a lightweight alternative to hosted pgvector under the existing Supabase capacity constraint, subject to course requirements. No structured-to-text record join or second redundant vector index is needed.

The shared assessment function accepts text, structured fields, or both. Text is scored by the existing NLP classifier; complete structured fields are scored by the saved extended classifier. Missing structured inputs are reported, not fabricated. Scores remain separate. For text, the system retrieves similar historical passages and forwards the original model results and evidence to a locally hosted Qwen2.5 3B language model via Ollama. Structured-only assessment has no text retrieval. The generator returns source IDs, exact quotes and cautious interpretations; automatic validation requires valid citations, quotes and source-category coverage. On failure, the system explicitly returns deterministic score summaries and any retrieved evidence. A local LLM avoids paid API usage but needs model weights, compute and final runtime configuration.

The historical evidence is context, not proof of the current posting's fraud status. A similarity score is not a probability of fraud. Exact quote validation does not establish semantic grounding, factual accuracy or prompt-injection robustness; human review is needed. No causal model feature attribution is claimed. Text quotes refer to normalized text, not necessarily original punctuation/capitalization. The maximum similarity over chunks can favor longer postings. The design retrieves nearest passages without an empirically validated similarity cutoff. Future work can evaluate reranking, calibration and near-duplicate controls.

## Verification status — fill from real execution before submission

- Ten synthetic unit tests passed in the artifact construction environment using fake embeddings/LLM responses and a small fitted synthetic extended classifier, with earlier package sources. No real pretrained model was downloaded, no actual user branch was modified, and actual Mac artifacts were unavailable here.
- Real extended model smoke test: pending output.
- Real index: pending manifest (training posting count, passage count, dimension, fraud label count, input hashes, model revision).
- Held-out validation retrieval: pending sample size, mean top-1 cosine, label-agreement diagnostic, human-reviewed relevance precision.
- Explanation review: pending local LLM attempts, validated quote count, manually assessed grounded observations and failure cases. Do not report automatic citation checks as semantic grounding.
- Combined and structured-only real inference, regression suite and final Docker/FastAPI integration: pending teammate/local verification.

The generated setup describes how to collect these results. The actual retrieval and explanation metrics must come from those runs; none are fabricated in this draft. Airflow, frontend, CI and shared documentation remain coordinated integration tasks rather than duplicate implementations in this module.
