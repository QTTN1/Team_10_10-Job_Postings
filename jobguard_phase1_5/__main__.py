

import argparse,json
from pathlib import Path
from .ingestion import collect,DEFAULT_SOURCES
from .preparation import prepare
from .storage import polars_analysis
from .supabase_storage import preflight,plan_upload,upload,query_database
from .common import read_json

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=['ingest','prepare','db-check','db-plan','database','sql','analyze','train-structured','train-nlp','predict-nlp','predict-structured','all'])
    p.add_argument('--root',type=Path,default=Path.cwd(),help='Existing repository or folder containing uploaded Parquet inputs')
    p.add_argument('--out',type=Path,default=Path(__file__).parent/'output')
    p.add_argument('--sources',type=Path,default=DEFAULT_SOURCES)
    p.add_argument('--limit',type=int,default=25)
    p.add_argument('--max-structured-rows',type=int,default=100000,help='0 uses entire labeled internship dataset')
    p.add_argument('--offline',action='store_true',help='For all: reuse existing snapshots, do not request live data')
    p.add_argument('--sample-per-source',type=int,default=1000)
    p.add_argument('--public-limit',type=int,default=500)
    p.add_argument('--allow-write',action='store_true',help='Explicitly authorize bounded Supabase upload; database command only')
    p.add_argument('--text'); p.add_argument('--record',type=Path)
    a=p.parse_args(); a.out.mkdir(parents=True,exist_ok=True)
    if a.max_structured_rows<0:p.error('max-structured-rows must be >=0')
    def show(result): print(json.dumps(result,indent=2,default=str))
    if a.command=='ingest' or (a.command=='all' and not a.offline):show(collect(a.out,a.sources,a.limit))
    if a.command in ('prepare','all'):show(prepare(a.root,a.out))
    if a.command=='db-check':show(preflight(a.root))
    if a.command in ('db-plan','all'):show(plan_upload(a.out,a.sample_per_source,a.public_limit))
    if a.command=='database':show(upload(a.root,a.out,a.sample_per_source,a.public_limit,a.allow_write))
    if a.command=='sql':show(query_database(a.root,a.out))
    if a.command in ('analyze','all'):show(polars_analysis(a.out))
    if a.command in ('train-structured','all'):
        from .modeling import train_structured
        show(train_structured(a.out,a.max_structured_rows))
    if a.command in ('train-nlp','all'):
        from .modeling import train_nlp
        show(train_nlp(a.out))
    if a.command=='predict-nlp':
        from .predict import predict_nlp
        if not a.text:p.error('--text required')
        show(predict_nlp(a.text,a.out))
    if a.command=='predict-structured':
        from .predict import predict_structured
        if not a.record:p.error('--record required')
        show(predict_structured(read_json(a.record),a.out))
if __name__=='__main__':main()
