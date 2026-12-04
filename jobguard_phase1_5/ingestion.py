


import json, re, time, urllib.request, urllib.parse
from pathlib import Path
from .common import now, write_json, read_json, clean_text

DEFAULT_SOURCES=Path(__file__).with_name('sources.json')

def endpoint(source):
    board=source['board']
    if not re.fullmatch(r'[A-Za-z0-9_-]+',board): raise ValueError('Invalid board token')
    if source['provider']=='greenhouse': return f'https://boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true'
    if source['provider']=='lever': return f'https://api.lever.co/v0/postings/{board}?mode=json'
    raise ValueError('Unsupported provider')

def normalize(source, payload, observed_at, limit=25):
    provider=source['provider']
    jobs=payload['jobs'] if provider=='greenhouse' else payload
    if not isinstance(jobs,list): raise ValueError('Unexpected response schema')
    rows=[]
    for job in jobs[:limit]:
        if job.get('id') is None: continue
        if provider=='greenhouse':
            title=job.get('title'); location=(job.get('location') or {}).get('name'); raw=job.get('content'); url=job.get('absolute_url'); updated=job.get('updated_at'); employment=None
        else:
            title=job.get('text'); cat=job.get('categories') or {}; location=cat.get('location'); employment=cat.get('commitment'); raw=job.get('descriptionPlain') or job.get('description'); url=job.get('hostedUrl'); updated=None
        if not title or not url: continue
        rows.append(dict(posting_id=f"{source['source_id']}:{job['id']}",source_id=source['source_id'],external_id=str(job['id']),title=title,company_name=source['company'],location=location,employment_type=employment,description=raw,description_clean=clean_text(raw),source_url=url,source_updated_at=updated,ingested_at=observed_at,fraud_label=None))
    return rows

def collect(out, sources=DEFAULT_SOURCES, limit=25):
    if not 1<=limit<=100: raise ValueError('Limit must be 1–100 per source')
    out=Path(out); raw=out/'raw_public'; raw.mkdir(parents=True,exist_ok=True)
    config=read_json(sources); results=[]; failures=[]
    if len({s['source_id'] for s in config})!=len(config): raise ValueError('Duplicate source IDs')
    for source in config:
        sid=source['source_id']
        if sid in {'internships','jobs','nlp'} or not re.fullmatch(r'[A-Za-z0-9_-]+',sid): raise ValueError('Invalid source ID')
        url=endpoint(source); ts=now()
        try:
            request=urllib.request.Request(url,headers={'User-Agent':'JobGuard academic ingestion/1.0','Accept':'application/json'})
            with urllib.request.urlopen(request,timeout=30) as response:
                payload=json.loads(response.read(30_000_001))
            snapshot=raw/f'{sid}_{ts.replace(":","-")}.json'
            write_json(snapshot,{'source':source,'endpoint':url,'ingested_at':ts,'payload':payload})
            rows=normalize(source,payload,ts,limit)
            if not rows: raise ValueError('No valid postings returned')
            write_json(snapshot,{'source':source,'endpoint':url,'ingested_at':ts,'payload':payload,'selected_rows':rows})
            write_json(raw/f'{sid}_latest.json',rows)
            results.append({'source':sid,'count':len(rows),'snapshot':snapshot.name})
        except Exception as exc:
            failures.append({'source':sid,'error':str(exc)})
        time.sleep(1)
    report={'success':results,'failures':failures}
    write_json(out/'reports'/'ingestion.json',report)
    if failures: raise RuntimeError(f'Ingestion incomplete: {failures}. Successful snapshots retained; retry or change source config.')
    return report

def public_rows(out):
    # Include all historical observations, with latest version of a source record winning.
    latest={}
    for f in sorted((Path(out)/'raw_public').glob('*.json')):
        if f.name.endswith('_latest.json'): continue
        snap=read_json(f)
        # Ingestion snapshots retain the full raw payload. Persist selected records separately below.
        if 'selected_rows' not in snap: continue
        for row in snap['selected_rows']:
            key=row['posting_id']
            if key not in latest or row['ingested_at']>=latest[key]['ingested_at']: latest[key]=row
    for f in sorted((Path(out)/'raw_public').glob('*_latest.json')):
        for row in read_json(f):
            key=row['posting_id']
            if key not in latest or row['ingested_at']>=latest[key]['ingested_at']: latest[key]=row
    return list(latest.values())
