import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine

load_dotenv()
url = os.environ["DATABASE_URL"].replace("postgresql://", "postgresql+psycopg://", 1)
engine = create_engine(url)

CLEAN = Path(__file__).resolve().parent.parent / "data" / "clean"

for name in ["postings", "company_details", "recruiters", "fraud_signals"]:
    df = pd.read_parquet(CLEAN / f"{name}.parquet")
    df.to_sql(
        name, engine, if_exists="replace", index=False, chunksize=1000, method="multi"
    )
    print(f"{name}: {len(df):,} rows")
