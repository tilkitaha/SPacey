"""Reproduce the grouped evaluation and generate a self-contained dashboard."""
import os
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
import hashlib, json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import average_precision_score, roc_auc_score

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'results'
FEATURES='koi_period koi_duration koi_depth koi_impact koi_model_snr koi_steff koi_slogg koi_srad koi_kepmag'.split()
DIGEST='c456a4a0b24c06540a7138f98cc891a4037b607b7898d552e38f3a8b852a242b'
URL='https://exoplanetarchive.ipac.caltech.edu/TAP/sync?query=select+kepid,kepoi_name,koi_disposition,koi_pdisposition,'+','.join(FEATURES)+'+from+cumulative&format=csv'

def read():
    raw=ROOT/'data/koi.csv'
    if hashlib.sha256(raw.read_bytes()).hexdigest()!=DIGEST:
        raise ValueError('Snapshot changed. Audit labels and update the digest before retraining.')
    d=pd.read_csv(raw)
    assert d.kepoi_name.is_unique and set(d.koi_disposition)=={'CONFIRMED','FALSE POSITIVE','CANDIDATE'}
    return d

def models():
    return dict(linear=make_pipeline(StandardScaler(),LogisticRegression(max_iter=1000)),
                trees=HistGradientBoostingClassifier(max_leaf_nodes=15,max_iter=120,learning_rate=.07,
                        l2_regularization=1,early_stopping=False,random_state=42))

def run():
    OUT.mkdir(exist_ok=True)
    raw=read()
    d=raw.dropna(subset=FEATURES).copy().reset_index(drop=True)
    x=d[FEATURES].copy()
    for col in ['koi_period','koi_duration','koi_depth','koi_model_snr','koi_srad']:
        x[col]=np.log1p(x[col])
    assert np.isfinite(x).all().all()
    d['y']=d.koi_disposition.map({'CONFIRMED':1,'FALSE POSITIVE':0})
    # Assign all signals, including unlabeled ones, by host before filtering labels.
    for fold,(tr,te) in enumerate(GroupKFold(5,shuffle=True,random_state=42).split(x,groups=d.kepid)):
        assert set(d.kepid.iloc[tr]).isdisjoint(d.kepid.iloc[te])
        tr=tr[d.y.iloc[tr].notna()]
        d.loc[te,'fold']=fold
        for name,m in models().items():
            m.fit(x.iloc[tr],d.y.iloc[tr])
            d.loc[te,name]=m.predict_proba(x.iloc[te])[:,1]
    d['fold']=d.fold.astype(int)
    a=d[d.y.notna()].copy()
    c=d[d.y.isna()].sort_values(['trees','kepoi_name'],ascending=[False,True])
    a.to_csv(OUT/'validation.csv',index=False)
    c.to_csv(OUT/'candidates.csv',index=False)
    report=dict(rows=len(raw),hosts=raw.kepid.nunique(),excluded=len(raw)-len(d),labeled=len(a),
                positive=int(a.y.sum()),candidates=len(c),prevalence=a.y.mean(),source=URL)
    scores=[]
    for f,group in [('pooled',a),('depth_under_500ppm',a[a.koi_depth<500]),*a.groupby('fold')]:
        for name in ['linear','trees']:
            order=group.sort_values([name,'kepoi_name'],ascending=[False,True])
            scores.append(dict(fold=f,model=name,n=len(group),ap=average_precision_score(group.y,group[name]),
                auc=roc_auc_score(group.y,group[name]),precision20=order.y.iloc[:len(group)//5].mean()))
    pd.DataFrame(scores).to_csv(OUT/'metrics.csv',index=False)
    report['scores']=scores
    (OUT/'summary.json').write_text(json.dumps(report,indent=2))
    print(report)
    # Pooled out-of-fold curves, with identical tie breaking to the CSV report.
    for name in ['linear','trees']:
        order=a.sort_values([name,'kepoi_name'],ascending=[False,True])
        report[name]=[int(order.y.iloc[:len(a)*k//100].sum()) for k in range(101)]
    report['queue']=c[['kepoi_name','kepid','koi_period','koi_duration','koi_depth','trees','linear']].values.tolist()
    template=ROOT/'dashboard.template.html'
    if template.exists():
        (ROOT/'SPacey.html').write_text(template.read_text().replace('__DATA__',json.dumps(report)),encoding='utf8')
if __name__=='__main__':
    run()
