
# JobGuard — Data Engineering and Machine Learning Pipeline

## Overview

This package extends the existing JobGuard team repository with multi-source data ingestion, Polars data processing, structured and NLP classification, model evaluation, and prediction on newly collected job postings.

## Contributions and Existing Team Work

This implementation builds on Laura Perkins's original data preparation, Parquet dataset organization, and Supabase database infrastructure.

The original team scripts and datasets are preserved. The new pipeline extends the existing work through:

- Public job posting ingestion from Cloudflare and GitLab using Greenhouse APIs.
- Multi-source schema standardization and Polars transformations.
- Data validation, source tracking, and relational dataset auditing.
- Structured and NLP fraud classification.
- Model comparison, feature analysis, and evaluation visualizations.
- Batch prediction on newly collected job postings.

## Data Sources

| Source | Prepared records |
|---|---:|
| Historical internship dataset | 1,000,000 |
| Historical structured job dataset | 2,000 |
| Historical NLP dataset | 17,879 |
| Cloudflare | 25 |
| GitLab | 25 |
| Total | 1,019,929 |

New public postings have unknown fraud labels and are excluded from supervised training and performance evaluation.

## Installation

Run the following commands from the repository root:

```bash
python -m pip install -r jobguard_phase1_5/requirements.txt
```

## Running the Pipeline

```bash
python -m jobguard_phase1_5 ingest --limit 25
python -m jobguard_phase1_5 prepare
python -m jobguard_phase1_5 analyze
python -m jobguard_phase1_5 train-structured
python -m jobguard_phase1_5 train-nlp
python -m jobguard_phase1_5.extended_modeling
python -m jobguard_phase1_5.model_evaluation
python -m jobguard_phase1_5.feature_importance
python -m jobguard_phase1_5.nlp_error_analysis
python -m jobguard_phase1_5.public_predictions
```

The historical datasets must be available in their expected repository locations. The preparation pipeline supports existing cleaned Parquet files as fallback inputs.

New API snapshots may differ from the original experiment. Exact reproduction requires the original input versions and software environment.

## Machine Learning Results

| Model | Precision | Recall | F1 | ROC-AUC |
|---|---:|---:|---:|---:|
| Baseline Logistic Regression | 0.3825 | 0.6138 | 0.4713 | 0.7256 |
| Baseline Random Forest | 0.3524 | 0.7260 | 0.4745 | 0.7254 |
| Extended Logistic Regression | 0.5722 | 0.6131 | 0.5920 | 0.8304 |
| Extended Random Forest | 0.5826 | 0.5967 | 0.5896 | 0.8271 |
| TF-IDF + Logistic Regression | 0.7622 | 0.6855 | 0.7219 | 0.9261 |
| TF-IDF + MLP | 0.8548 | 0.6667 | 0.7491 | 0.9325 |

Models are selected using validation average precision. Structured and NLP models are evaluated on separate datasets.

The extended structured experiment adds payment requirements, registration fees, grammatical errors, and verification status. Fraud score is excluded because of potential target leakage.

## Public Posting Inference

All 50 newly collected job postings were successfully scored using the selected NLP model. None exceeded the classification threshold.

These results demonstrate operational inference, not classification accuracy, because independent fraud labels are unavailable.

## Database and Storage

The existing Supabase database contains four relational tables: postings, company_details, recruiters, and fraud_signals.

The current implementation uses local Parquet storage for newly prepared data and model development while preserving the existing Supabase infrastructure.

The SQL scripts in `sql/` support auditing, validation, and analysis of the existing database.

The separate schema and upload functions represent a proposed database extension that has not been deployed. Automated database integration remains pending because of storage limits and unavailable connection credentials. Database write commands should not be executed without team approval.

## Results and Testing

Selected metrics, reports, and visualizations are available in `results/`.

Generated datasets, model artifacts, raw API snapshots, local credentials, and environment files are excluded from version control.

Run automated tests using:

```bash
python -m pytest -q jobguard_phase1_5/tests
```

## Limitations

- Historical datasets have different feature sets and label definitions.
- The structured dataset's label-generation process has not been independently verified.
- Extended feature experiments are exploratory.
- Model scores are not calibrated real-world fraud probabilities.
- Exact duplicate grouping does not prevent all near-duplicate leakage.
- New public postings do not have independently verified fraud labels.
- The current structured prediction function still uses the baseline model; extended model integration remains pending.
- RAG, orchestration, and application integration are subsequent development stages.