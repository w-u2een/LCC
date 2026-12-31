"""Run one confirmed AGY CLI invocation. Do not retry or expand permissions."""
import json,contextlib,guard,workspace,events,host_usage
from pathlib import Path
from managed import managed
from guard import Blocked
import subprocess
import time
from monitor import save
from lcc_bridge import begin,hook
from agy_output import KINDS, UUID, classify, extract, schema, snapshot, transcript

def run(exe,out,task,model,mode,effort,limit,kind,permit):
    try:
        job=getattr(permit,'job',{})
        lock=workspace.locks(Path(job['root']),job['writes'],guard.ROOT/'write-locks') if job.get('writes') and job.get('delivery','direct')=='direct' else contextlib.nullcontext()
        with lock:
            return _execute(exe,out,task,model,mode,effort,limit,kind,permit)
    except Exception:
        if not permit.claimed and getattr(permit,'run',None):guard.abandon_member(permit.run,permit.mid)
        raise
    finally:
        if permit.claimed:permit.finish('record_failed')


def _execute(exe,out,task,model,mode,effort,limit,kind,permit):
    out.mkdir(parents=True,exist_ok=False)
    cwd=out/'workspace'
    cwd.mkdir()
    job=getattr(permit,'job',{})
    owner=None
    protection='unknown'
    try:
        with guard.reader() as c:
            row=guard.get(c,permit.run)
            owner=row['owner']
            protection=['strict','away','bounded'][row['away']]
    except Exception:pass
    initial=host_usage.sample(owner)
    stream=job.get('stream',bool(job.get('files')))
    if 'root' in job:
        workspace.stage(job,cwd,workspace.bind(job))
        permit.workspace=cwd
        if not job.get('writes'):
            task=('Use read_file only. No run_command, shell or directory listing. If blocked return partial findings. '
                  +'Read these files relative to '+str(cwd)+': '+json.dumps(job['files'],ensure_ascii=False)+'\n'+task)
        if len(task)>22000:raise ValueError('file_index_too_long')
        task+='\nRead the supplied project mirror. Only edit these relative files: '+json.dumps(job.get('writes',[]))+'. Do not delete, delegate, install, publish or access other directories. Report status, conflicts, changes, tests and risks briefly.'
    state=dict(state='running',model=model,effort=effort,mode=mode,format=kind,started=time.time())
    if job:state.update(protection=protection,scope=workspace.scope(job),delivery=job.get('delivery','direct'))
    if 'resume' in job:
        state.update(parent=job['resume'],round=permit.materials['round'])
    save(out/'status.json',state)
    permit.announce=lambda:begin(out,state,'AGY',title=out.parent.name,prompt=task)
    args=[exe,'--mode','accept-edits' if job.get('writes') else 'plan','--sandbox','--disable-slash-commands','--model',model,
          '--output-format','stream-json' if stream else 'json','--print-timeout',str(limit)+'s']
    if 'resume' in job:args.extend(['--conversation',permit.materials['conversation']])
    if kind in KINDS: args.extend(['--json-schema',json.dumps(schema(kind))])
    args.extend(['-p',task])
    tags=set()
    started=time.monotonic()
    before=None
    cid=permit.materials['conversation'] if 'resume' in job else None
    offset=None
    try:
        if cid:
            from agy_output import position
            offset=position(cid)
            state['conversation']=cid
        try: before=snapshot()
        except OSError: pass
        with managed(permit,args,limit+20,cwd=cwd,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE) as child:
            state['pid']=child.pid
            save(out/'status.json',state)
            try:stdout,stderr=events.collect(child,out,state) if stream else child.communicate()
            except ValueError:
                state['exit']=child.returncode
                tags.add('invalid_stream')
                raise
            proc=subprocess.CompletedProcess(args,child.returncode,stdout,stderr)
        state['exit']=proc.returncode
        try:
            result=json.loads(proc.stdout)
            if not isinstance(result,dict): raise ValueError
        except ValueError:
            result={}
            tags.add('invalid_envelope')
        if isinstance(result.get('conversation_id'),str):
            cid=result['conversation_id']
            if UUID.fullmatch(cid): state['conversation']=cid
        if isinstance(result.get('usage'),dict):
            state['usage']={k:v for k,v in result['usage'].items() if k.endswith('_tokens') and type(v)==int and v>=0}
        if isinstance(result.get('duration_seconds'),(float,int)):
            state['seconds']=result['duration_seconds']
        mismatch=result.get('model') and result['model']!=model
        if mismatch:tags.add('route_mismatch')
        if proc.returncode or mismatch or result.get('status')!='SUCCESS':
            tags.update(classify(proc.stderr))
            tags.update(classify(result.get('error','')))
            tags.add('cli_failed')
        else:
            value=extract(kind,result)
            if value is None: tags.add('missing_or_incomplete_output')
            else:
                target=out/(KINDS[kind][0] if kind in KINDS else 'answer.md')
                with target.open('xb') as f: f.write(value.encode('utf8'))
                state['artifact']=target.name
                if 'root' in job:
                    baseline={k:permit.materials[k] for k in ('root','checks')}
                    def allowed():
                        guard.check(permit.run)
                        with guard.reader() as c:guard.require(guard.gate(c)=='open','paused')
                    if result.get('denied_actions'):raise ValueError('denied actions')
                    state['changed']=workspace.publish(job,cwd,baseline,out,allowed)
                    if not job.get('writes') or job.get('delivery')=='copy':
                        try:state['source_changed']=workspace.bind(job)!=baseline
                        except (ValueError,OSError):state['source_changed']=True
                        if state['source_changed']:tags.add('source_changed')
                        if job.get('writes') and not state['changed']:tags.add('no_change')
                state.update(state='completed',artifact=target.name)
    except ValueError as exc:
        tags.add(str(exc) if str(exc) in ('scope violation or deletion','source conflict','no change','denied actions') else 'invalid_delivery')
    except Blocked as exc:
        state['state']='timeout' if str(exc)=='timeout' else 'blocked'
        tags.add(str(exc))
    except subprocess.TimeoutExpired:
        tags.add('timeout')
    except Exception as exc:
        tags.add(type(exc).__name__)
    if state['state'] not in ('completed','blocked','timeout'):
        state['state']='failed'
    if state['state'] in ('failed','timeout'):
        if before is not None:
            try:
                extra,draft=transcript(before,cid,task,model,cwd,kind,offset=offset)
                tags.update(extra)
                if draft:
                    with (out/'draft.txt').open('xb') as f: f.write(draft.encode('utf8'))
                    if state['state']=='failed' and not state.get('artifact'):state.update(state='recovered_draft',artifact='draft.txt')
                    else:tags.add('draft_available')
            except Exception as exc: tags.add(type(exc).__name__)
    state['host']=host_usage.delta(owner,initial,state.setdefault('sample_window',{}))
    state.update(diagnostics=sorted(tags),wall_seconds=round(time.monotonic()-started,2))
    try:save(out/'status.json',state)
    except OSError:
        state.update(state='record_failed',diagnostics=state['diagnostics']+['status_save_failed'])
        if permit.claimed:hook('update',out,state)
        raise
    if permit.claimed:hook('update',out,state)
    permit.finish(state['state'])
    print(json.dumps(state,ensure_ascii=True))
    return 0 if state['state']=='completed' else 1
