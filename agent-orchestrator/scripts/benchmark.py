"""Offline paired-trial report, no provider calls or pricing inference."""
from collections import defaultdict
import json,sys
from pathlib import Path

def summarize(rows):
    groups=defaultdict(list)
    for r in rows:
        if type(r['accepted']) is not bool or not r['task']:raise ValueError('missing verdict')
        groups[r['strategy']].append(r)
    report={}
    for label,group in groups.items():
        accepted=sum(r['accepted'] for r in group)
        out=report[label]=dict(trials=len(group),accepted=accepted)
        for key in ('host_tokens','worker_tokens','wall_seconds','rework','interventions'):
            series=[r.get(key) for r in group]
            out[key+'_per_accepted']=sum(series)/accepted if accepted and all(type(x) in (int,float) and x>=0 for x in series) else None
    return report

if __name__=='__main__':
    print(json.dumps(summarize(json.loads(Path(sys.argv[1]).read_text('utf-8-sig'))),allow_nan=False,indent=2))
