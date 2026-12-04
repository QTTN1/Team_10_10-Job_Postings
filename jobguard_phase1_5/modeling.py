from pathlib import Path
import numpy as np
import pandas as pd
from .common import write_json
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import LinearSVC
from sklearn.calibration import CalibratedClassifierCV

SEED=42
# Intentionally exclude fraud_score, target, identity columns, engineered fraud indicators.
# These fields are an illustrative subset, not all available from pasted job text.
NUM=['company_age','linkedin_presence','website_available','domain_age_months','stipend','job_description_length','recruiter_experience_years','recruiter_response_time_hours','social_media_presence']
CAT=['employment_type','work_mode','industry','company_size','recruiter_email_type']

def group_splits(y,groups):
    from sklearn.model_selection import StratifiedGroupKFold
    y=np.asarray(y,dtype=int); groups=np.asarray(groups)
    folds=list(StratifiedGroupKFold(n_splits=5,shuffle=True,random_state=SEED).split(np.zeros(len(y)),y,groups))
    test=folds[0][1]; val=folds[1][1]; train=np.concatenate([folds[i][1] for i in (2,3,4)])
    sets=[set(groups[x]) for x in (train,val,test)]
    if any(sets[i]&sets[j] for i,j in ((0,1),(0,2),(1,2))): raise RuntimeError('Group leakage')
    if any(len(np.unique(y[x]))!=2 for x in (train,val,test)): raise ValueError('Every split must contain both labels')
    return train,val,test

def threshold_for(y,p):
    from sklearn.metrics import precision_recall_curve
    precision,recall,threshold=precision_recall_curve(y,p)
    f=2*precision[:-1]*recall[:-1]/np.maximum(precision[:-1]+recall[:-1],1e-12)
    return float(threshold[np.argmax(f)]) if len(threshold) else .5

def metrics(y,p,threshold):
    from sklearn.metrics import average_precision_score,roc_auc_score,precision_score,recall_score,f1_score,accuracy_score,confusion_matrix,brier_score_loss
    pred=(p>=threshold).astype(int)
    return {'average_precision':float(average_precision_score(y,p)),'roc_auc':float(roc_auc_score(y,p)),'precision':float(precision_score(y,pred,zero_division=0)),'recall':float(recall_score(y,pred,zero_division=0)),'f1':float(f1_score(y,pred,zero_division=0)),'accuracy':float(accuracy_score(y,pred)),'brier_score':float(brier_score_loss(y,p)),'confusion_matrix':confusion_matrix(y,pred,labels=[0,1]).tolist(),'threshold':float(threshold),'support':int(len(y)),'positives':int(np.sum(y))}

def structured_input(df):
    missing=set(NUM+CAT)-set(df.columns)
    if missing: raise ValueError(f'Missing features: {sorted(missing)}')
    x=df[NUM+CAT].copy()
    for c in NUM: x[c]=pd.to_numeric(x[c],errors='coerce').replace([np.inf,-np.inf],np.nan)
    for c in CAT: x[c]=x[c].map(lambda v:str(v) if pd.notna(v) else np.nan).astype(object)
    return x

def structured_models():
    from sklearn.compose import ColumnTransformer
    from sklearn.preprocessing import OneHotEncoder,StandardScaler
    from sklearn.impute import SimpleImputer
    from sklearn.pipeline import Pipeline
    from sklearn.linear_model import LogisticRegression
    from sklearn.ensemble import RandomForestClassifier
    def prep():
        return ColumnTransformer([('numeric',Pipeline([('impute',SimpleImputer(strategy='median',keep_empty_features=True)),('scale',StandardScaler())]),NUM),('categorical',Pipeline([('impute',SimpleImputer(strategy='constant',fill_value='missing')),('onehot',OneHotEncoder(handle_unknown='ignore',min_frequency=5))]),CAT)])
    return {'logistic':Pipeline([('features',prep()),('classifier',LogisticRegression(max_iter=500,class_weight='balanced',random_state=SEED))]),'random_forest':Pipeline([('features',prep()),('classifier',RandomForestClassifier(n_estimators=80,max_depth=16,min_samples_leaf=5,class_weight='balanced_subsample',n_jobs=2,random_state=SEED))])}


def nlp_models():
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.pipeline import Pipeline
    from sklearn.linear_model import LogisticRegression
    from sklearn.neural_network import MLPClassifier
    
    def tfidf():
        return TfidfVectorizer(ngram_range=(1,2),min_df=2,max_features=20000,sublinear_tf=True,strip_accents="unicode",dtype=np.float32)
    return {
        "tfidf_logistic":Pipeline([
            ("tfidf",tfidf()),
            ("classifier",LogisticRegression(max_iter=500,class_weight="balanced",random_state=SEED))
        ]),
        "tfidf_mlp":Pipeline([
            ("tfidf",tfidf()),
            ("classifier",MLPClassifier(hidden_layer_sizes=(64,),max_iter=20,batch_size=128,random_state=SEED))
        ]),
        "tfidf_naive_bayes":Pipeline([
            ("tfidf",tfidf()),
            ("classifier",MultinomialNB())
        ]),
        "tfidf_svm":Pipeline([
            ("tfidf",tfidf()),
            ("classifier",CalibratedClassifierCV(LinearSVC(class_weight="balanced",random_state=SEED),cv=3))
        ])
    }

def balanced_indices(y,train):
    # Oversample training data only, up to a 1:2 minority:majority ratio.
    rng=np.random.default_rng(SEED); positive=train[y[train]==1]; negative=train[y[train]==0]; minority,majority=sorted([positive,negative],key=len)
    needed=max(0,len(majority)//2-len(minority))
    return rng.permutation(np.concatenate([train,rng.choice(minority,needed,replace=True)])) if needed else train

def evaluate_models(branch,x,y,groups,ids,models,out):
    import joblib, sklearn
    train,val,test=group_splits(y,groups); out=Path(out); modeldir=out/'models'/branch; modeldir.mkdir(parents=True,exist_ok=True)
    splits=pd.DataFrame({'posting_id':ids,'split':''}); splits.loc[train,'split']='train'; splits.loc[val,'split']='validation'; splits.loc[test,'split']='test'; splits.to_csv(modeldir/'splits.csv',index=False)
    results={}; fitted={}
    for name,model in models.items():
        idx=balanced_indices(y,train) if name=='tfidf_mlp' else train
        # Fit vectorizer on original training text only, then oversample matrix.
        if name=='tfidf_mlp':
            vectorizer=model.named_steps['tfidf']; vectorizer.fit(x.iloc[train]); model.named_steps['classifier'].fit(vectorizer.transform(x.iloc[idx]),y[idx])
        else: model.fit(x.iloc[idx],y[idx])
        pv=model.predict_proba(x.iloc[val])[:,1]; threshold=threshold_for(y[val],pv)
        pt=model.predict_proba(x.iloc[test])[:,1]
        result={'validation':metrics(y[val],pv,threshold),'test':metrics(y[test],pt,threshold)}
        results[name]=result; fitted[name]=model
        joblib.dump({'model':model,'threshold':threshold,'branch':branch,'features':NUM+CAT if branch=='structured' else ['description_clean'],'sklearn_version':sklearn.__version__},modeldir/f'{name}.joblib',compress=3)
        pd.DataFrame({'posting_id':np.asarray(ids)[test],'fraud_label':y[test],'score':pt,'predicted_label':(pt>=threshold).astype(int)}).to_csv(modeldir/f'{name}_test_predictions.csv',index=False)
    winner=max(results,key=lambda k:results[k]['validation']['average_precision'])
    report={'branch':branch,'selection':'validation average precision (test is reporting only)','selected_model':winner,'seed':SEED,'split_counts':{n:{'rows':len(i),'fraudulent':int(y[i].sum())} for n,i in [('train',train),('validation',val),('test',test)]},'models':results,'score_warning':'Scores are not verified real-world probabilities; thresholds tuned only on validation; calibration not fitted.'}
    write_json(modeldir/'metrics.json',report); return report

def train_structured(out,max_rows=100000):
    import polars as pl
    p=Path(out)/'clean'/'internships_training.parquet'
    df=pl.read_parquet(p,columns=['posting_id','is_fake_posting']+NUM+CAT)
    # Random sample for local CPU; use --max-structured-rows 0 for all rows.
    if max_rows and df.height>max_rows: df=df.sample(n=max_rows,seed=SEED,shuffle=True)
    df=df.to_pandas(); x=structured_input(df); y=df.is_fake_posting.to_numpy(dtype=int)
    groups=pd.util.hash_pandas_object(x,index=False).astype(str).to_numpy()
    # Group exact duplicate feature vectors; no matching record crosses splits.
    report=evaluate_models('structured',x,y,groups,df.posting_id.to_numpy(),structured_models(),out)
    report.update({'dataset':'internships only; other sources have different label definitions','sample_rows':len(df),'features':NUM+CAT,'excluded':'fraud_score and engineered fraud signals, identifiers and company name','limitation':'Synthetic/unknown target-generation mechanism and possible correlated company records; scores not validated on new public data.'}); write_json(Path(out)/'models'/'structured'/'metrics.json',report); return report

def train_nlp(out):
    import polars as pl
    df=pl.read_parquet(Path(out)/'clean'/'nlp_training.parquet',columns=['posting_id','description_clean','fraudulent']).to_pandas()
    # Identical normalized descriptions grouped; conflicting labels are reported, not hidden.
    df=df[df.description_clean.str.strip().ne('')].reset_index(drop=True)
    groups=df.description_clean.map(lambda s:__import__('hashlib').sha256(s.encode()).hexdigest()).to_numpy(); y=df.fraudulent.to_numpy(dtype=int)
    report=evaluate_models('nlp',df.description_clean,y,groups,df.posting_id.to_numpy(),nlp_models(),out)
    report.update({'dataset':'NLP labeled dataset only','duplicate_text_groups':int(pd.Series(groups).duplicated().sum()),'neural_model':'Feed-forward MLP on TF-IDF; not a transformer or LSTM','limitation':'Exact text groups cannot detect near duplicates; no real-world fraud validation.'}); write_json(Path(out)/'models'/'nlp'/'metrics.json',report); return report