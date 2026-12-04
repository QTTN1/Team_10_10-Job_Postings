import pytest
from jobguard_phase1_5.supabase_storage import sanitize, upload, TABLES

def test_private_historical_text():
    row={'posting_id':'nlp:1','description':'historical data','description_clean':'historical data','description_length':15,'word_count':2}
    assert sanitize('posting_text',row)==('nlp:1',None,None,15,2)

def test_public_text_bounded():
    row={'posting_id':'greenhouse_test:1','description':'x'*5000,'description_clean':'x'*5000}
    assert len(sanitize('posting_text',row)[1])==4000

def test_upload_opt_in(tmp_path):
    with pytest.raises(RuntimeError,match='No database changes'):
        upload(tmp_path,tmp_path)

def test_feature_types():
    row={'posting_id':'internships:1','company_size':'large','company_age':'12.5','website_available':float('nan')}
    values=dict(zip(TABLES['company_features'],sanitize('company_features',row)))
    assert values['company_age']==12.5 and values['website_available'] is None
