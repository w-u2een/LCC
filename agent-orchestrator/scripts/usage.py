"""Read only DSH v4 session events. Never keep message content in usage reports."""
import json, re, subprocess, sys, os, argparse
from pathlib import Path
from collections import Counter
from math import isfinite
from provider_env import provider_env

HOME=Path(os.environ.get('DSH_HOME',Path.home()/'.dsh')).resolve()
SID=re.compile(r'(?:session-)?[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}')
def rows(sid):
    if not SID.fullmatch(sid): raise ValueError('invalid session ID')
    paths=list((HOME/'sessions').glob('*/'+sid+'/session.v4.jsonl.zstd'))
    if len(paths)!=1: raise ValueError('session log missing or ambiguous')
    exe=Path(sys.prefix)/'Library/bin/zstd.exe'
    with subprocess.Popen([str(exe),'-qdc',str(paths[0])],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,env=provider_env('reader')) as p:
        for line in p.stdout:
            yield json.loads(line)
        if p.wait(): raise ValueError('session log incomplete')
def usage(sid,start=0,rates=None):
    seen=set()
    pending=[(sid,start)]
    sessions=[]
    tasks={}
    total=Counter()
    warnings=[]
    price=0
    complete=True
    pricing_ok=bool(rates)
    threshold=rates.get('threshold') if isinstance(rates,dict) else None
    if rates is not None and (not isinstance(rates,dict) or not rates or
            ('threshold' in rates and (type(threshold) not in (int,float) or not isfinite(threshold) or threshold<0))):
        pricing_ok=False
        warnings.append('invalid pricing rules')
    while pending:
        key,offset=pending.pop()
        if key in seen: continue
        seen.add(key)
        part=Counter()
        tools=[]
        routes=set()
        board=False
        end=None
        last=offset
        valid=True
        try:
            for r in rows(key):
                data=r.get('data') or {}
                kind=r.get('type')
                seq=r.get('seq',0)
                last=max(seq,last)
                if kind=='team/mode': board=data.get('enabled')
                if seq<=offset: continue
                if kind=='subagent/catalog':
                    pending.append((data['childId'],0))
                if kind=='team/task':
                    task=data['task']
                    tasks[task['id']]=task['status']
                if kind=='tool/call': tools.append(data.get('name'))
                if kind=='turn/end': end=data.get('reason',{}).get('kind')
                if kind=='session/title-llm-request': warnings.append('title usage not reported')
                if kind!='assistant/message': continue
                source=data.get('message',{}).get('source') or {}
                if isinstance(source,dict) and source.get('model') and source.get('provider'):
                    routes.add(str(source.get('provider'))+'/'+source['model'])
                else:
                    valid=False
                    warnings.append('missing route')
                u=data.get('usage') or {}
                counts=[u.get(k,0) for k in ('inputTokens','outputTokens','cacheReadTokens','cacheWriteTokens')]
                if not {'inputTokens','outputTokens'}<=u.keys() or not all(type(n) is int and n>=0 for n in counts):
                    valid=False
                    warnings.append('incomplete usage')
                    continue
                a,b,c,w=counts
                if sum(counts)!=u.get('totalTokens',sum(counts)):
                    valid=False
                    warnings.append('token sum mismatch')
                part.update(input=a,output=b,cache_read=c,cache_write=w,requests=1)
                if pricing_ok:
                    tier='long' if threshold is not None and a+c+w>threshold else 'standard'
                    amounts=rates.get(tier)
                    if not isinstance(amounts,(list,tuple)) or len(amounts)!=4 or not all(
                            type(x) in (float,int) and isfinite(x) and x>=0 for x in amounts):
                        pricing_ok=False
                        warnings.append('missing or invalid price tier: '+tier)
                        continue
                    price+=sum(n*x for n,x in zip(counts,amounts))/1e6
        except (OSError,ValueError,KeyError,TypeError,AttributeError,OverflowError):
            valid=False
            warnings.append('partial or unavailable session data: '+str(key))
        if not end or not part.get('requests'):
            valid=False
            warnings.append('missing end or usage')
        complete=complete and valid
        total.update(part)
        sessions.append(dict(id=key,seq=last,team=board,tools=tools,routes=sorted(routes),usage=dict(part),end=end,complete=valid))
    if start: warnings.append('resumed session: pre-existing children not included')
    if rates and len({k for s in sessions for k in s['routes']})>1:
        warnings.append('mixed routes - estimate suppressed')
        pricing_ok=False
    return dict(complete=complete,sessions=sessions,tasks=tasks,usage=dict(total),warnings=sorted(set(warnings)),
                estimate=round(price,8) if pricing_ok and complete and total and isfinite(price) else None,actual=None)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('session')
    p.add_argument('--after',type=int,default=0)
    p.add_argument('--rates',type=Path)
    a=p.parse_args()
    print(json.dumps(usage(a.session,a.after,json.loads(a.rates.read_text('utf-8-sig')) if a.rates else None),indent=2))
