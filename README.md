# Team-10-10---Job-Postings

Team members (role): Tiye Ngachoko (app development), Laura Perkins (data cleaning and ingestion), Masoma Shoayb (machine learning), Ciera Simon (machine learning)

## Project Overview

This project creates a web application where users can input job postings to determine if it is likely to be fraudulent or not.

To achieve this, a Kaggle dataset of job postings with fraudulent marked, was was used to train a RAG LLM.

**add more stuff here about what we are doing**

## Project Breakdown

### Raw Data

The raw data was obtained from [Kaggle](https://www.kaggle.com/datasets/aiexplorer77/internship-scam-detection-dataset) and then stored on Supabase.

The data was then separated into 4 separate tables (*Company details*, *Recruiter details*, *Posting details*, and *Sentiment scores*)  to promote querying by category.

#### Table 1: Company details

This contains all columns pertaining to company details

- `industry`
- `location`
- `company_name`
- `company_size`
- `company_age`
- `linkedin_presence`
- `website_available`
- `dmoain_age_months`


#### Table 2: Recruiter details

This table contains the company's name and indicators of online presence

- `company_name`
- `recruiter_experience_years`
- `recruiter_email_type`
- `suspicious_email_domain`
- `recruiter_response_time_hours`
- `social_media_presence` (recruiter social media presence)

#### Table 3: Posting details

- `posting_date`
- `internship_title`
- `employment_type`
- `work_mode`
- `industry`
- `company_name`
- `stipend` (I will probably change this name to something more intuitive later)
- `job_description_length`

#### Table 4: Sentiment scores

- `posting_date`
- `internship_title`
- `company_name`
- `verification_status`
- `unrealistic_salary_flag`
- `payment_required`
- `registration_fee`
- `grammatical_errors`
- `vague_description_score`
- `urgency_score`
- `keyword_spam_score`
- `fake_certificate_offer`
- `emotional_manipulation_score`
- `phishing_language_score`
- `trust_signal_score`
- `fraud_score`
- `is_fake_posting`

## Data Sources and Preparation

JobGuard uses structured data and a separate NLP dataset to investigate fraudulent job and internship postings.

### 1. Structured Data Branch

The structured data branch uses two datasets:

| Dataset | Original Records | Original Columns |
|---|---:|---:|
| Internship Scam Dataset | 1,000,000 | 33 |
| Fake Job Posting Dataset | 2,000 | 5 |

The structured data is organized into feature tables covering company details, recruiter details, posting details, and fraud-related signals.

### 2. NLP Data Branch

The NLP branch uses the Kaggle **Real or Fake Job Posting Prediction** dataset.

The original dataset contains 17,880 job postings and 18 columns. Relevant columns include:

- `title`: Job title.
- `company_profile`: Company information.
- `description`: Job-posting description.
- `requirements`: Job requirements.
- `benefits`: Job benefits.
- `fraudulent`: Target label (0 = legitimate, 1 = fraudulent).

The `description` column is used for the initial NLP experiments.

#### 2.1 Dataset Inspection

Dataset inspection was performed using `python/inspect_nlp_dataset.py`.

The inspection covered dataset dimensions, data types, missing values, fraud label distribution, sample descriptions, and text length statistics.

**Initial dataset distribution:**

| Label | Category | Records | Percentage |
|---|---|---:|---:|
| 0 | Legitimate | 17,014 | 95.16% |
| 1 | Fraudulent | 866 | 4.84% |
| **Total** | | **17,880** | **100%** |

#### 2.2 Text Preprocessing

Text preprocessing was implemented in `python/nlp_preprocessing.py` using Pandas.

The preprocessing steps include:

- Removing records with missing or empty job descriptions.
- Decoding HTML entities.
- Removing HTML tags and URLs.
- Converting text to lowercase.
- Normalizing whitespace.
- Calculating description character length and word count.
- Preserving the original fraud labels.

After preprocessing, the dataset contains **17,878 job postings**.

The generated output is `data/clean/nlp_job_postings.parquet`.

Additional columns include:

| Column | Description |
|---|---|
| `description_clean` | Cleaned job-posting description |
| `description_length` | Number of characters in the cleaned description |
| `word_count` | Number of words in the cleaned description |

The `fraudulent` column is retained as the binary target variable for supervised NLP classification.

#### 2.3 NLP Development Status

| Component | Status |
|---|---|
| Dataset inspection | Completed |
| Text preprocessing | Completed |
| NLP exploratory data analysis (EDA) | Planned |
| TF-IDF feature extraction | Planned |
| Baseline text classification (Logistic Regression) | Planned |
| Model comparison and evaluation | Planned |
| RAG integration | Planned |

**Planned Next Steps**

1. Perform exploratory text analysis and compare legitimate and fraudulent job descriptions.
2. Extract text features using TF-IDF.
3. Train a baseline classification model using Logistic Regression.
4. Evaluate performance using precision, recall, F1-score, and PR-AUC.
5. Explore additional models and potential RAG integration.

### 3. Data Branch Separation

The NLP dataset is maintained separately from the structured data branch.

The two branches have different schemas, source datasets, and label definitions. The NLP dataset provides job-description text, while the structured datasets provide company, recruiter, posting, and fraud-related attributes.

Their records and labels will not be combined without first validating their definitions, relationships, and compatibility.

### 4. Data Storage Summary

| Data Branch | Output | Processing Tool |
|---|---|---|
| Structured | `company_details.parquet` | Pandas / Polars |
| Structured | `recruiters.parquet` | Pandas / Polars |
| Structured | `postings.parquet` | Pandas / Polars |
| Structured | `fraud_signals.parquet` | Pandas / Polars |
| NLP | `nlp_job_postings.parquet` | Pandas |

Parquet outputs are stored under `data/clean/`.
