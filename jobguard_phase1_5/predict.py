



from pathlib import Path
from .common import clean_text,read_json

def predict_nlp(text,out):
    import pandas as pd,joblib
    cleaned=clean_text(text)
    if not cleaned: raise ValueError('A nonempty job description is required')
    directory=Path(out)/'models'/'nlp'; name=read_json(directory/'metrics.json')['selected_model']; artifact=joblib.load(directory/f'{name}.joblib')
    score=float(artifact['model'].predict_proba(pd.Series([cleaned]))[0,1]); threshold=artifact['threshold']
    return {'model':name,'branch':'nlp','score':score,'threshold':threshold,'flagged':score>=threshold,'warning':'Model score, not proof of fraud or calibrated real-world probability.'}

def predict_structured(record,out):
    import pandas as pd,joblib
    from .modeling import NUM,CAT,structured_input
    # Do not silently fabricate unknown fields. Require all expected inputs.
    missing=[c for c in NUM+CAT if c not in record or record[c] is None or record[c]=='']
    if missing: return {'branch':'structured','available':False,'missing_fields':missing}
    directory=Path(out)/'models'/'structured'; name=read_json(directory/'metrics.json')['selected_model']; artifact=joblib.load(directory/f'{name}.joblib'); score=float(artifact['model'].predict_proba(structured_input(pd.DataFrame([record])))[0,1]); threshold=artifact['threshold']
    return {'available':True,'branch':'structured','model':name,'score':score,'threshold':threshold,'flagged':score>=threshold,'warning':'Model score, not proof of fraud or calibrated real-world probability.'}
