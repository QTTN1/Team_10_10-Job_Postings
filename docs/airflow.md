```mermaid
flowchart TB
  subgraph docker["Docker · Airflow 3.4 · LocalExecutor"]
    direction TB
    subgraph train["jobguard_train · manual trigger"]
      direction LR
      RAW[data/raw + data/clean] --> prepare_full
      prepare_full --> train_structured & train_nlp & train_extended --> evaluate
    end
      subgraph daily["<br/>jobguard_daily · @daily · 2 retries, 5 min apart"]
      direction LR
      ingest --> prepare_public --> validate{{"validate<br/>(stops bad data)"}} --> predict
      check_models{{"check_models<br/>(stops if no model)"}} --> predict
      predict --> db_plan --> db_load{{"db_load<br/>(gated + size limits)"}}
      predict -.-> CSV[output/predictions/*.csv]
    end
    train_nlp -. output/models .-> check_models
  end
  API[Greenhouse API<br/>Cloudflare + GitLab] --> ingest
  db_load --> DB[(Supabase<br/>jobguard_phase15)] --> FastAPI --> React
```