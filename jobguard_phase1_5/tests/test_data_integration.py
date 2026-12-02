"""Synthetic fixtures only; this does not claim to test actual historical data."""
import pytest
pl=pytest.importorskip('polars'); pytest.importorskip('pyarrow')
from jobguard_phase1_5.preparation import prepare,FEATURES
from jobguard_phase1_5.storage import polars_analysis
from jobguard_phase1_5.supabase_storage import make_payload
from jobguard_phase1_5.common import write_json

def test_local_pipeline(tmp_path):
    root=tmp_path/'repo'; clean=root/'data'/'clean'; clean.mkdir(parents=True); out=tmp_path/'out'
    fields={c:[1,2] for cols in FEATURES.values() for c in cols}
    fields.update(job_title=['A','B'],company_name=['Corp A','Corp B'],industry=['IT','Other'],location=['US','US'],employment_type=['Full-time','Part-time'],recruiter_email_type=['corporate','personal'],is_fake_posting=[0,1],fraud_score=[.1,.9]); pl.DataFrame(fields).write_parquet(clean/'internships.parquet')
    pl.DataFrame({'job_title':['C'],'salary_inr':[100],'company_type':['small'],'employment_type':['Full-time'],'label':[0]}).write_parquet(clean/'jobs.parquet')
    pl.DataFrame({'job_id':[1,2],'title':['D','E'],'description':['<p>Real job</p>','Pay fee'],'fraudulent':[0,1]}).write_parquet(clean/'nlp_job_postings.parquet')
    row=dict(posting_id='greenhouse_test:1',source_id='greenhouse_test',external_id='1',title='Public',company_name='Test',location='US',employment_type=None,description='New role',description_clean='new role',source_url='https://example.com/job',source_updated_at=None,ingested_at='2026-12-01',fraud_label=None)
    write_json(out/'raw_public'/'greenhouse_test_latest.json',[row])
    report=prepare(root,out); assert report['rows']['postings']==6 and report['rows']['posting_labels']==5
    data,plan=make_payload(out); assert plan['rows']['postings']==6 and plan['rows']['posting_labels']==5
    text={r[0]:r for r in data['posting_text']}
    assert text['nlp:1'][1] is None and text['greenhouse_test:1'][1]=='New role'
    assert polars_analysis(out)
