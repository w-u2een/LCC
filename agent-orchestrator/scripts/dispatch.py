"""DSH request orchestrator. Runs only with --execute. Send prompts through stdin."""
import tempfile,argparse,json,os,re,shutil,subprocess,threading,time
from pathlib import Path
import yaml
from doctor import inspect
from guard import Permit,Blocked
from managed import managed
from usage import usage
from manifest import validate
from materials import binding
from monitor import save
from lcc_bridge import begin,hook
from swarm import policy,verified

def require(cond,msg):
    if not cond: raise ValueError(msg)

def prepare(job,root,info):
    validate('DSH',job)
    name=job['id']
    mode=job.get('mode','single')
    require(mode!='swarm' or info['team'],'team not available')
    write=job.get('write',False)
    timeout=job.get('timeout',1800)
    prompt=job['prompt']
    key=job['model']
    require(key in info['models'],'model not found in doctor')
    provider,model=key.split('/',1)
    config=dict(provider=provider,model=model)
    if 'effort' in job:
        require(job['effort'] in info['models'][key],'undeclared effort')
        config['reasoningEffort']=job['effort']
    count=job.get('members',2)
    patch,prefix=policy(mode,count)
    patch.insert(0,dict(id='agent-default-model',config=config))
    dest=root/name
    dest.mkdir()
    cwd=dest/'workspace'
    resume=job.get('resume')
    cursor=0
    material=binding(job)
    if resume is not None:
        sid=material['sid']
        cwd=Path(material['cwd'])
        cursor=material['cursor']
    else:
        cwd.mkdir()
        for src in job.get('files',[]):
            path=Path(src)
            shutil.copyfile(path,cwd/path.name)
        require(binding(job,cwd)==material,'materials_changed')
    overlay=dest/'patch.yml'
    content=yaml.safe_dump(patch,sort_keys=False).encode('utf8')
    overlay.write_bytes(content)
    require(not re.search(r'[%!"&|<>^()\r\n]',str(overlay)+info['cli']),'use a simple Windows path')
    cmd=[info['cli'],'--profile','headless','--patch',str(overlay),'--permission-mode',
         'workspace-write' if write else 'read-only','--approval-policy','never','--json']
    if resume is not None: cmd+=['--session-id',sid]
    cmd+=['-']
    state=dict(state='prepared',cwd=str(cwd),mode=mode,model=key,effort=job.get('effort'),write=write,after=cursor)
    if resume is None:
        state['input_files']=[entry[1] for entry in material]
    if mode=='swarm':state['members']=count
    save(dest/'status.json',state)
    permit=Permit('DSH',name,job,material,cwd if resume is None else None,(overlay,content))
    return dest,cmd,(prefix+prompt).encode(),state,timeout,count,permit

def run(plan):
    dest,cmd,task,state,timeout,count,permit=plan
    started=time.monotonic()
    def update(**kw):
        state.update(kw,seconds=round(time.monotonic()-started,2))
        save(dest/'status.json',state)
        if permit.claimed:hook('update',dest,state)
    final={}
    tools=[]
    visible=""
    published=0
    try:
        with tempfile.TemporaryFile() as errors:
            with managed(permit,cmd,timeout,cwd=state['cwd'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=errors) as proc:
                update(state='running',pid=proc.pid,started=time.time())
                proc.stdin.write(task)
                proc.stdin.close()
                for line in proc.stdout:
                    try: e=json.loads(line)
                    except (ValueError,UnicodeError): continue
                    typ=e.get('type')
                    if typ=='session': update(session=e['sessionId'])
                    elif typ=='status': update(phase=e.get('phase'))
                    elif typ=='text':
                        visible=(visible+str(e.get('text','')))[:150000]
                        if time.monotonic()-published>2:
                            hook('text',dest,text=visible)
                            published=time.monotonic()
                    elif typ=='tool_call':
                        tools.append(e.get('tool'))
                        update(last_tool=tools[-1],calls=len(tools),phase='tool: '+str(tools[-1]))
                    elif typ=='final': final=e
                proc.stdout.close()
                rc=proc.wait()
                errors.seek(0)
                err=errors.read()
        ok=rc==0 and (final.get('reason') or {}).get('kind')=='completed'
        result=('team_unverified' if state['mode']=='swarm' else 'evidence_missing') if ok else 'failed'
        if final.get('text'): (dest/'answer.md').write_text(final['text'],encoding='utf8')
        if state.get('session'):
            report=usage(state['session'],state['after'])
            save(dest/'usage.json',report)
            hook('report',dest,report=report)
            state['usage']=report['usage']
            state['usage_complete']=report['complete']
            if ok and state['mode']=='swarm':
                if verified(report,count):result='completed'
            elif ok and report['complete'] and report['sessions'][0]['end']=='completed':
                result='completed'
            state['routes']=sorted({k for s in report['sessions'] for k in s['routes']})
            if ok and state['routes'] and state['routes']!=[state['model']]: result='route_mismatch'
        codes=[s for s in ('MISSING_CREDENTIAL','INVALID_CREDENTIAL','429','401','403','ETIMEDOUT') if s.encode() in err]
        update(state=result,exit=rc,tools=tools,diagnostics=codes)
    except Blocked as exc:
        if visible:(dest/'partial.txt').write_text(visible,'utf8')
        if state.get('session'):
            try:
                report=usage(state['session'],state['after'])
                save(dest/'usage.json',report)
                state.update(usage=report['usage'],usage_complete=False)
            except Exception:state['usage_complete']=False
        update(state='timeout' if str(exc)=='timeout' else 'blocked',diagnostics=[str(exc)])
    except Exception as exc:
        update(state='failed',error=type(exc).__name__)
    finally:permit.finish(state['state'])
    return state

def main(batch=False):
    p=argparse.ArgumentParser()
    p.add_argument('manifest',type=Path)
    p.add_argument('--out',required=True,type=Path)
    p.add_argument('--execute',action='store_true')
    if batch: p.add_argument('--workers',type=int,choices=range(1,5),default=2)
    p.add_argument('--confirmed',action='store_true',help='Only after the user selects this plan')
    args=p.parse_args()
    if args.execute and not args.confirmed: p.error('Show the recommended plan and wait for the user selection first.')
    data=json.loads(args.manifest.read_text('utf-8-sig'))
    jobs=data if batch else [data]
    require(isinstance(jobs,list) and 1<=len(jobs)<=8,'1..8 jobs')
    require(not batch or all(j.get('mode')!='swarm' and 'resume' not in j for j in jobs),'no nested teams or concurrent resumes')
    for j in jobs:validate('DSH',j,batch=batch)
    info=inspect()
    root=args.out.resolve()
    root.mkdir(parents=True,exist_ok=False)
    plans=[prepare(j,root,info) for j in jobs]
    if not args.execute:
        print('Prepared only. No inference. Use a NEW --out for --execute.');return
    for i,(j,plan) in enumerate(zip(jobs,plans)):
        plan[3]['batch_size']=len(plans)
        plan[-1].announce=lambda j=j,plan=plan,i=i:begin(plan[0],plan[3],'DSH',role=j['id'],title=root.name,prompt=j['prompt'],first=i==0,many=len(plans)>1,resume=j.get('resume'))
    if batch:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=args.workers) as pool: states=list(pool.map(run,plans))
    else: states=[run(plans[0])]
    print(json.dumps(states,indent=2))
    if any(s['state']!='completed' for s in states): raise SystemExit(1)
if __name__=='__main__': main()
