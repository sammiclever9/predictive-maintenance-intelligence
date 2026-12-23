"""Check the report's offline snapshot and visual bindings; run from any directory."""
from pathlib import Path
from datetime import datetime
import base64, collections, gzip, json, re
P=Path(__file__).resolve().parent
Q=P/'BearingReplay.SemanticModel/definition/tables/Signals.tmdl'
def check(source: Path) -> None:
    data=json.loads(source.read_text(encoding='utf-8'))
    raw=Q.read_text(encoding='utf-8')
    section=raw.split('Snapshot = Text.Combine({',1)[1].split('}),',1)[0]
    rows=json.loads(gzip.decompress(base64.b64decode(''.join(re.findall(r'"([A-Za-z0-9+/=]+)"',section)))))
    assert len(rows)==len({tuple(r[:2]) for r in rows})==660
    run,=data['runs']
    seen={tuple(r[:2]):r for r in rows}
    for b in run['bearings']:
        for j,(key,fn) in enumerate([('baseline','baseline_score'),('model','model_score')]):
            metric=b['metrics'][key]; emitted=[]; streak=0; last=None
            for p in b['points']:
                t=datetime.fromisoformat(p['time']); row=seen[(b['id'],p['time'])]
                assert row[2]==p['phase'].title() and row[3+j]==p[fn]
                reset=(p['phase']!='evaluation' or p[fn]<1.0)
                if last is not None and (t-last).total_seconds()>1.5*3600:streak=0
                streak=0 if reset else streak+1
                is_start=streak==3
                if is_start: emitted.append(p['time'])
                assert row[5+j]==int(is_start)
                if b['id']=='B1' and p['time']==metric['first_alert']:
                    expected_minutes=round((datetime.fromisoformat(run['end'])-t).total_seconds()/60)
                else: expected_minutes=None
                assert row[7+j]==expected_minutes
                last=t
            assert emitted==metric['episode_times']
    assert [sum(r[i] for r in rows) for i in (5,6)]==[6,6]
    assert [sum(r[i] for r in rows if r[0]!='B1') for i in (5,6)]==[5,4]
    assert [max(r[i] or 0 for r in rows) for i in (7,8)]==[3980,3860]
    assert collections.Counter(r[2] for r in rows)=={'Reference':192,'Calibration':192,'Evaluation':276}
    measures=set(re.findall(r"^\tmeasure '([^']+)' =",raw,re.M)); cols=set(re.findall(r'^\tcolumn (\w+)\s*$',raw,re.M))
    def walk(node):
        if isinstance(node,dict):
            for key in ('Measure','Column'):
                if key in node and isinstance(node[key],dict) and 'Property' in node[key]:
                    v=node[key]
                    assert v['Expression']['SourceRef']['Entity']=='Signals'
                    assert v['Property'] in (measures if key=='Measure' else cols)
            for v in node.values():walk(v)
        elif isinstance(node,list):
            for v in node:walk(v)
    for f in (P/'BearingReplay.Report').rglob('visual.json'):walk(json.loads(f.read_text()))
    print('PASS: 660 observations, 1,320 scores, all alert timestamps, lead intervals, and report bindings.')
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('source',type=Path,nargs='?',default=P.parent/'outputs/studio.json')
    check(parser.parse_args().source)
