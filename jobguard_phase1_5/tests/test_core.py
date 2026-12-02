import numpy as np
import pandas as pd
import pytest
from jobguard_phase1_5.common import clean_text
from jobguard_phase1_5.ingestion import endpoint,normalize,public_rows
from jobguard_phase1_5.common import write_json
from jobguard_phase1_5.modeling import group_splits,threshold_for,metrics,balanced_indices,structured_models,nlp_models,NUM,CAT,evaluate_models

SRC={'provider':'greenhouse','source_id':'greenhouse_test','company':'Test employer','board':'test'}

def test_clean():
    assert clean_text('<p>Hello &amp; WORLD</p><p>Visit https://example.com</p>')=='hello & world visit'
    assert clean_text(None)==''
    assert clean_text('<script>alert(1)</script><div>Hi</div>')=='hi'

def test_normalization():
    row=normalize(SRC,{'jobs':[{'id':1,'title':'Analyst','content':'<p>Data</p>','absolute_url':'https://example.com/jobs/1'}]},'2026-12-01T00:00:00Z')[0]
    assert row['posting_id']=='greenhouse_test:1' and row['fraud_label'] is None and row['description_clean']=='data'
    assert endpoint(SRC).endswith('/test/jobs?content=true')
    with pytest.raises(ValueError):endpoint({**SRC,'board':'../../private'})

def test_dedup(tmp_path):
    r={'posting_id':'source:1','ingested_at':'2026-12-01','title':'A'}
    write_json(tmp_path/'raw_public'/'s1.json',{'selected_rows':[r]})
    write_json(tmp_path/'raw_public'/'s2_latest.json',[{**r,'ingested_at':'2026-12-02','title':'B'}])
    assert public_rows(tmp_path)[0]['title']=='B' and len(public_rows(tmp_path))==1

def test_group_split():
    y=np.tile([0,0,1,1],50); groups=np.repeat(np.arange(100),2); a,b,c=group_splits(y,groups)
    assert len(set(a)|set(b)|set(c))==len(y)
    assert not set(groups[a])&set(groups[c]); assert not set(groups[a])&set(groups[b]); assert not set(groups[b])&set(groups[c])
    sampled=balanced_indices(y,a); assert set(sampled)<=set(a)

def test_metrics():
    y=np.array([0,0,1,1]); p=np.array([.1,.2,.7,.9]); t=threshold_for(y,p); assert metrics(y,p,t)['f1']==1

def test_structured_model_smoke(tmp_path):
    from jobguard_phase1_5.modeling import structured_input
    n=100; y=np.arange(n)%2
    x=pd.DataFrame({**{c:np.arange(n)+y for c in NUM},**{c:np.where(y,'A','B') for c in CAT}})
    result=evaluate_models('structured',structured_input(x),y,np.arange(n),np.array([f'test:{i}' for i in range(n)]),structured_models(),tmp_path)
    assert result['selected_model'] in ('logistic','random_forest')
    assert (tmp_path/'models'/'structured'/'metrics.json').exists()

def test_nlp_model_smoke(tmp_path):
    from jobguard_phase1_5.predict import predict_nlp
    n=100; y=np.arange(n)%2; x=pd.Series([('registration fee suspicious' if label else 'data analyst role')+f' position {i}' for i,label in enumerate(y)])
    models=nlp_models(); models['tfidf_mlp'].set_params(classifier__max_iter=2)
    result=evaluate_models('nlp',x,y,np.arange(n),np.array([f'test:{i}' for i in range(n)]),models,tmp_path)
    assert result['selected_model'] in ('tfidf_mlp','tfidf_logistic')
    assert 0<=predict_nlp('Data analyst job',tmp_path)['score']<=1
