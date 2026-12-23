from pathlib import Path
from datetime import datetime
import csv,json,hashlib,re
import numpy as np
from .raw import entries
from .download import ROOT
FEATURES=['rms','crest','kurtosis','mid_fraction','high_fraction']
FIELDS=['run','bearing','time','source_ordinal','samples']+FEATURES
ENDPOINT={'set1':{'B3':'Inner-race defect','B4':'Roller-element defect'},'set2':{'B1':'Outer-race failure'}}
RUNS={'set1':('1st_test.rar',2156,8,[0,2,4,6]),'set2':('2nd_test.rar',984,4,[0,1,2,3])}
N=20480;FS=20000
def hashfile(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def compute(x):
    if x.ndim!=2 or x.shape[0]!=N or not np.isfinite(x).all():raise ValueError('invalid waveform')
    a=x-x.mean(axis=0);r=np.sqrt((a*a).mean(axis=0))
    if np.any(r<=0):raise ValueError('constant waveform')
    c=np.max(np.abs(a),axis=0)/r;k=np.mean((a/r)**4,axis=0)
    hz=np.fft.rfftfreq(N,1/FS);ps=np.abs(np.fft.rfft(a*np.hanning(N)[:,None],axis=0))**2;total=ps[hz>0].sum(axis=0)
    return np.column_stack([r,c,k,ps[(hz>=1000)&(hz<5000)].sum(axis=0)/total,ps[(hz>=5000)&(hz<=10000)].sum(axis=0)/total])
def extract():
    rows=[];manifest={}
    for run,(f,expected,width,sel) in {'set2':RUNS['set2']}.items():
        path=ROOT/'data/raw'/f
        names=sorted(b for b,_ in entries(path) if re.fullmatch(r'\d{4}(?:\.\d{2}){5}',b));n=len(names)
        if n!=expected or len(set(names))!=n:raise ValueError('bad acquisition count')
        keep={}
        for i,b in enumerate(names):keep.setdefault(b[:13],(b,i+1))
        wanted={b:i for b,i in keep.values()};seen=0
        for b,raw in entries(path,wanted):
            if raw is None:continue
            x=np.fromstring(raw.decode(),sep=' ');t=datetime.strptime(b,'%Y.%m.%d.%H.%M.%S').isoformat()
            if len(x)!=N*width:raise ValueError('bad waveform length')
            for j,row in enumerate(compute(x.reshape(N,width)[:,sel])):
                rows.append([run,'B'+str(j+1),t,wanted[b],N,*[format(v,'.10g') for v in row]])
            seen+=1
        if seen!=len(wanted):raise ValueError('missing retained waves')
        conv=lambda b:datetime.strptime(b,'%Y.%m.%d.%H.%M.%S').isoformat()
        manifest[run]={'raw_archive':f,'archive_sha256':hashfile(path),'raw_snapshots':n,'retained_snapshots':seen,'source_channels':width,'used_channels_one_based':[j+1 for j in sel],'start':conv(names[0]),'end':conv(names[-1]),'retained_end':conv(max(wanted)),'last_snapshot_is_retained':names[-1] in wanted,'samples_per_snapshot':N,'nominal_hz':FS}
    out=ROOT/'data/derived';out.mkdir(exist_ok=True,parents=True);rows.sort(key=lambda r:tuple(r[:3]))
    with (out/'feature_summary.csv').open('w',newline='') as f:w=csv.writer(f,lineterminator='\n');w.writerow(FIELDS);w.writerows(rows)
    (out/'manifest.json').write_text(json.dumps({'feature_sha256':hashfile(out/'feature_summary.csv'),'runs':manifest},indent=2)+'\n')
if __name__=='__main__':extract()

