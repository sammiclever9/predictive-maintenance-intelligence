"""Single-run exploratory offline condition-monitoring replay; scores are not failure probabilities."""
from pathlib import Path
import json, sqlite3
import numpy as np, pandas as pd
from sklearn.ensemble import IsolationForest
from .download import ROOT
from .features import FEATURES,ENDPOINT,hashfile
N_REF=48;N_CAL=48;PERSIST=3;MAX_GAP=1.5;Q=.99
def event_episodes(points,col,cut=1.,persist=PERSIST):
    out=[];streak=0;prev=None
    for p in points:
        t=pd.Timestamp(p['time'])
        if prev is None or (t-prev).total_seconds()>MAX_GAP*3600 or p['phase']!='evaluation':streak=0
        if p['phase']=='evaluation' and p[col]>=cut:
            streak+=1
            if streak==persist:out.append(p['time'])
        else:streak=0
        prev=t
    return out
def refs(x):
    if len(x)<N_REF:raise ValueError('insufficient reference')
    z=np.log(np.clip(x.to_numpy(float),1e-12,None));base=np.median(z[:N_REF],axis=0)
    scale=np.maximum(.05,1.4826*np.median(np.abs(z[:N_REF]-base),axis=0))
    return (z-base)/scale
def read_verified():
    p=ROOT/'data/derived/feature_summary.csv';man=json.loads((p.parent/'manifest.json').read_text())
    if hashfile(p)!=man['feature_sha256']:raise ValueError('feature manifest mismatch')
    f=pd.read_csv(p);key=['run','bearing','time']
    if f.duplicated(key).any() or f.isna().any().any() or not np.isfinite(f[FEATURES]).all().all():raise ValueError('invalid feature grain or values')
    if not f.samples.eq(20480).all() or (f[FEATURES[:3]]<=0).any().any() or ((f[FEATURES[3:]]<0)|(f[FEATURES[3:]]>1)).any().any():raise ValueError('invalid feature domain')
    if set(f.run)!=set(man['runs']):raise ValueError('unexpected run')
    for k,m in man['runs'].items():
        group=f[f.run==k]
        if set(group.bearing)!=set(['B1','B2','B3','B4']) or len(group)!=4*m['retained_snapshots'] or not group.groupby('time').size().eq(4).all():raise ValueError('incomplete channels')
    cx=sqlite3.connect(':memory:');cx.executescript((ROOT/'sql/warehouse.sql').read_text());rows=list(f.itertuples(index=False,name=None));q='INSERT INTO features VALUES('+','.join('?'*len(f.columns))+')'
    with cx:cx.executemany(q,rows)
    # Whole-batch snapshot replacement by building a fresh typed mart before publishing.
    frame=pd.read_sql_query('SELECT * FROM features ORDER BY run,bearing,time',cx)
    integrity=cx.execute('PRAGMA integrity_check').fetchone()[0];cx.close()
    if integrity!='ok' or len(frame)!=len(rows):raise ValueError('warehouse integrity failure')
    return frame,man
def summarize(points,key,end,fault):
    ev=[p for p in points if p['phase']=='evaluation'];s=event_episodes(points,key)
    return {'first_alert':s[0] if s else None,'lead_hours':round((pd.Timestamp(end)-pd.Timestamp(s[0])).total_seconds()/3600,5) if s and fault else None,'episodes':len(s),'evaluation_snapshots':len(ev),'above_threshold':sum(p[key]>=1 for p in ev),'episode_times':s}
def build(f,man):
    groups={};X=[];cal=[];ref_cal=[]
    for (run,b),g in f.groupby(['run','bearing'],sort=True):
        g=g.sort_values('time').reset_index(drop=True);z=refs(g[FEATURES])
        rmsratio=g.rms.to_numpy()/float(g.rms.iloc[:N_REF].median());groups[run,b]=g,z,rmsratio
        if run=='set2':
            X.append(z[:N_REF]);cal.append(z[N_REF:N_REF+N_CAL]);ref_cal.extend(rmsratio[N_REF:N_REF+N_CAL])
    mdl=IsolationForest(n_estimators=200,max_samples=128,contamination='auto',random_state=23,n_jobs=1).fit(np.vstack(X))
    mlim=float(np.quantile(-mdl.score_samples(np.vstack(cal)),Q,method='higher'));blim=float(np.quantile(ref_cal,Q,method='higher'))
    runs=[];sums={}
    for run,m in sorted(man['runs'].items()):
        bearings=[]
        for b in ['B1','B2','B3','B4']:
            g,z,r=groups[run,b];start=pd.Timestamp(m['start']);ms=-mdl.score_samples(z)/mlim;bs=r/blim
            rows=[]
            for i,v in enumerate(g.itertuples(index=False)):
                phase='reference' if i<N_REF else ('calibration' if run=='set2' and i<N_REF+N_CAL else 'evaluation')
                t=pd.Timestamp(v.time);row={'time':v.time,'hours':round((t-start).total_seconds()/3600,6),'phase':phase,'rms':v.rms,'kurtosis':v.kurtosis,'crest':v.crest,'high_fraction':v.high_fraction,'baseline_score':round(float(bs[i]),8),'model_score':round(float(ms[i]),8)}
                rows.append(row)
            fault=ENDPOINT[run].get(b);stats={k:summarize(rows,col,m['end'],fault) for k,col in [('baseline','baseline_score'),('model','model_score')]}
            bearings.append({'id':b,'label':'Bearing '+b[1],'endpoint_fault':fault,'endpoint_label':fault or 'No endpoint fault reported','points':rows,'metrics':stats})
        runs.append({'id':run,'label':'Set '+run[-1]+' · within-run replay','holdout':False,'start':m['start'],'end':m['end'],'endpoint_note':'Endpoint = last raw acquisition; documented endpoint defects do not label onset.','raw_snapshots':m['raw_snapshots'],'retained_snapshots':m['retained_snapshots'],'bearings':bearings})
    ho=runs[0]
    for key,col in [('baseline','baseline_score'),('model','model_score')]:
        companions=[b for b in ho['bearings'] if not b['endpoint_fault']];failed=[b for b in ho['bearings'] if b['endpoint_fault']]
        early=[p for b in ho['bearings'] for p in [q for q in b['points'] if q['phase']=='evaluation'][:24]]
        proxy=sum(len(event_episodes([q for q in b['points'] if q['phase']=='evaluation'][:24],col)) for b in ho['bearings'])
        sums[key]={'endpoint_cases':len(failed),'alerted_endpoint_cases':sum(v['metrics'][key]['first_alert'] is not None for v in failed),'lead_hours':failed[0]['metrics'][key]['lead_hours'],'companion_bearings':len(companions),'companion_bearings_with_alert':sum(v['metrics'][key]['episodes']>0 for v in companions),'companion_episodes':sum(v['metrics'][key]['episodes'] for v in companions),'early_proxy_snapshots':len(early),'early_proxy_episodes':proxy,'early_proxy_above_threshold':sum(p[col]>=1. for p in early)}
    return {'schema_version':1,'source':{'name':'IMS Bearing Data Set','url':'https://data.nasa.gov/dataset/ims-bearings','citation':'J. Lee, H. Qiu, G. Yu, J. Lin and Rexnord Technical Services (2007), IMS, University of Cincinnati; NASA Prognostics Data Repository, NASA Ames.','license_note':'NASA lists other-license-specified; this project distributes only original computed summaries, not donor waveforms or the source PDF.'},
        'scope':'Historical replay of Set 2 only: one rig and four bearings, no independent run holdout or live plant connection.',
        'methods':[{'key':'rms','name':'RMS-only baseline','description':'Centered RMS divided by its bearing-specific commissioning median, then scaled to a Set 2 calibration-block threshold.'},{'key':'model','name':'Isolation Forest','description':'Multifeature unsupervised anomaly score learned on early Set 2 reference block; higher scores are more unusual, not failure probabilities.'}],
        'policy':{'fit':'First 48 observations per bearing in Set 2 for local reference scaling and shared model fit. These are assumed, not confirmed, healthy.','calibration':'Next 48 retained observations per bearing in the same Set 2 experiment; separate upper empirical 99th-percentile threshold for each method.','test':'Last 69 retained observations per bearing are chronological evaluation within the same experiment. No independent experimental holdout.','threshold_multiplier':1.,'persistence':3,'max_gap_hours':1.5,'reference_count':48,'calibration_count':48,'threshold_quantile':Q,'model_threshold':mlim,'baseline_threshold':blim,'comparison':'>='},
        'runs':runs,'metrics':sums,'quality':{'raw_snapshots':sum(r['raw_snapshots'] for r in runs),'retained_snapshots':sum(r['retained_snapshots'] for r in runs),'bearing_records':len(f),'samples_per_snapshot':20480,'nominal_hz':20000,'feature_names':FEATURES,'test_runs':0,'independent_holdout_runs':0,'test_bearings':4},
        'notes':['Default alert is issued on the third consecutive qualifying evaluation snapshot; a gap exceeding 1.5 hours resets the streak.','Study uses one earliest available snapshot per clock-hour. Missing hours are not interpolated.','An alert-to-endpoint interval is not measured fault onset, repair lead time or remaining useful life.','Other bearings share the same shaft and may respond to common vibration; they have no reported endpoint defect but are not confirmed healthy.','No event-by-event labels support sensitivity, specificity, false-positive rate or failure probability claims.','The tail of Set 2 includes two unusually quiet raw records on all channels; the last acquisition is a recording boundary, not proof of recovery.','Changing a threshold or persistence is retrospective sensitivity analysis; no prescription, intervention, downtime savings or real-time alert is validated.']}
def main():
    f,m=read_verified();r=build(f,m);o=ROOT/'outputs';o.mkdir(exist_ok=True);(o/'studio.json').write_text(json.dumps(r,allow_nan=False,ensure_ascii=False,separators=(',',':'))+'\n')
    report={k:v for k,v in r.items() if k!='runs'};report['runs']=[{**g,'bearings':[{k:v for k,v in b.items() if k!='points'} for b in g['bearings']]} for g in r['runs']]
    (o/'evaluation.json').write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)+'\n');print(json.dumps({'quality':r['quality'],'within_run':r['metrics']},indent=2))
