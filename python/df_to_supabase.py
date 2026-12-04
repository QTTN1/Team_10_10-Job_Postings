import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine

load_dotenv()
url = os.environ["DATABASE_URL"].replace("postgresql://", "postgresql+psycopg://", 1)
engine = create_engine(url)

CLEAN = Path(__file__).resolve().parent.parent / "data" / "clean"


import io

import psycopg

raw_url = os.environ["DATABASE_URL"]

for name in ["postings", "company_details", "recruiters", "fraud_signals"]:
    df = pd.read_parquet(CLEAN / f"{name}.parquet")

    # create the empty table (column names + types) with pandas
    df.head(0).to_sql(name, engine, if_exists="replace", index=False)

    # stream the rows in with COPY
    buf = io.StringIO()
    df.to_csv(buf, index=False, header=False)
    buf.seek(0)

    with psycopg.connect(raw_url) as conn, conn.cursor() as cur:
        with cur.copy(f'COPY "{name}" FROM STDIN WITH (FORMAT csv)') as copy:
            copy.write(buf.read())

    print(f"{name}: {len(df):,} rows")
