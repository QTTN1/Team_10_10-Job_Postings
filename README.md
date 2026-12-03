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

  To Do List

JobGuard — Remaining Team Responsibilities
1. — RAG and ML integration
- [ ] Generate sentence embeddings using Sentence Transformers.
- [ ] Implement vector storage and similarity search.
- [ ] Retrieve relevant historical job postings.
- [ ] Integrate a free LLM for evidence-grounded explanations.
- [ ] Connect RAG with the existing NLP classifier.
- [ ] Integrate the extended structured model.
- [ ] Test RAG retrieval and explanation quality.
- [ ] Write the ML, NLP and RAG sections of the report.
2.  — Database and storage
- [ ] Resolve Supabase connection and storage limitations.
- [ ] Connect the Python pipeline to the existing database.
- [ ] Verify primary keys, relationships and data integrity.
- [ ] Establish storage for new postings and predictions, subject to capacity.
- [ ] Verify the existing SQL queries.
- [ ] Finalize the ERD.
- [ ] Write the data and database sections of the report.

3- FastAPI and React Application

- [ ] Develop the NLP prediction API endpoint for job description analysis.
- [ ] Develop the structured ML prediction API endpoint for company, recruiter and fraud-related attributes.
- [ ] Develop the RAG explanation endpoint for evidence-grounded explanations.
- [ ] Connect the selected trained models from both the structured ML and NLP pipelines to FastAPI.
- [ ] Connect the RAG retrieval and explanation pipeline to FastAPI.
- [ ] Create a job description submission interface.
- [ ] Create an optional structured information submission form.
- [ ] Display separate structured and NLP fraud risk scores, classification results, retrieved evidence and explanations.
- [ ] Handle missing structured information without generating unsupported predictions.
- [ ] Implement input validation and error handling.
- [ ] Test frontend and backend communication.
- [ ] Test the complete user workflow from job posting submission to prediction and explanation.
- [ ] Write the application development section of the report.

**Expected deliverable:** A functional web application that integrates both prediction pipelines and RAG, allowing users to assess potentially fraudulent job postings and receive evidence-grounded explanations.

**Dependencies:** Selected trained model artifacts, prediction functions, RAG implementation and agreed API input/output formats. Application development can begin before RAG is completed.
4. — Airflow orchestration
- [ ] Set up Airflow.
- [ ] Create a DAG using the existing Python pipeline.
- [ ] Automate public job data ingestion.
- [ ] Automate data cleaning, transformation and validation.
- [ ] Automate predictions on newly collected postings.
- [ ] Configure scheduling, task dependencies, retries and logging.
- [ ] Demonstrate a successful DAG execution.
- [ ] Create the workflow diagram.
- [ ] Write the orchestration section of the report.
5. — Docker, CI/CD and testing
- [ ] Review and extend the existing Dockerfile.
- [ ] Configure Docker Compose for the required services.
- [ ] Ensure consistent dependencies across environments.
- [ ] Configure GitHub Actions for automated testing.
- [ ] Run and expand the existing pytest tests.
- [ ] Implement end-to-end integration tests.
- [ ] Verify that the application runs in the containerized environment.
- [ ] Document installation and execution instructions.
- [ ] Write the infrastructure and testing sections of the report.
