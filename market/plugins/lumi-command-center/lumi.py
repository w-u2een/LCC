"""LCC MCP stdio transport. No inbound network listener or shell tool."""
import sys,json,time,os,secrets,re,subprocess,tempfile
from pathlib import Path
skill=Path(__file__).resolve().parents[3]/'agent-orchestrator'
if not (skill/'scripts/guard.py').is_file():skill=Path.home()/'.codex/skills/agent-orchestrator'
sys.path[:0]=[str(skill/'dashboard'),str(skill/'scripts')]
from panel import panel
from ledger import direct_record,PublicInputError
from manifest import validate
from ledger import display_policy,history,event,config,launch,safe,ROOT,dumps,db
base=ROOT/'runs'
plans={}
strtype={'type':'string','minLength':1}
def tool(name,desc,fields={},required=()):
    return dict(name='lcc_'+name,description=desc,inputSchema=dict(type='object',properties=fields,required=list(required),additionalProperties=False))
job={'job':strtype}
note=job|{'text':strtype,'member':strtype}
tools=[
tool('dashboard','Open web externally or return a single-use local URL for the visible in-app browser. Never share it.',{'view':{'type':'string','enum':['panel','web']}}),
tool('status','List recent runs or inspect one by job ID. No prompt bodies.',job),
tool('usage','Latest account snapshots with timestamps. Not individual charges.'),
tool('direct','Create one new public controller-only history record after local work. No dispatch or team acceptance.',dict(title=strtype,text=strtype),['title','text']),
tool('report','Record public progress on an existing job.',note,['job','text']),
tool('review','Record an evidence-based review.',note|{'decision':{'type':'string','enum':['采纳','修正','保留争议','待复核']}},['job','text','decision']),
tool('prepare','Stage one DSH or AGY manifest in memory for 15 min, no inference. DSH arrays select parallel mode. Follow agent-orchestrator.',{'platform':{'type':'string','enum':['DSH','AGY']},'title':strtype,'bounded_seconds':{'type':'integer','minimum':1,'maximum':7200},'manifest':{'type':'string','description':'JSON encoded manifest for the existing adapter'}},['platform','title','manifest']),
tool('beat','Renew only under active supervision. Supply the same controller_thread as dispatch. Never schedule automatic renewals.',job|{'controller_thread':strtype},['job']),
tool('dispatch','Launch a staged plan once, only after user approval of the current plan and expenses. For show_panel reuse active Lumi or call lcc_center once per batch. Do not open a duplicate.',{'controller_thread':strtype,'plan':strtype,'confirmed':{'type':'boolean'},'view':{'type':'string','enum':['panel','web']}},['plan','confirmed']),
tool('cancel','Request cancellation of this plugin run only when the user explicitly asks.',job,['job'])]
resource=dict(uri='ui://lumi/plans.html',name='Lumi plans',mimeType='text/html;profile=mcp-app')
choice=tool('choices','Display 1–4 previously prepared alternatives. Choice is not a dispatch.',{'plans':{'type':'array','items':strtype,'minItems':1,'maxItems':4}},['plans'])
choice['_meta']={'ui':{'resourceUri':resource['uri']}}
tools.append(choice)
import native,guard,jobs,routing,threading,diagnostic
route_options=dict(kind=routing.KINDS,strategy=routing.STRATEGIES,size=routing.SIZES,risk=routing.RISKS)
from monitor import atomic_text,save
seconds={'type':'integer','minimum':0,'maximum':600}
tools.extend([
    tool('route','Local recommendation only. Use implement for engineering work. No model call or payment.',
         {k:dict(strtype,enum=sorted(v)) for k,v in route_options.items()} |
         dict(coupled={'type':'boolean'},available={'type':'array','items':strtype}),['kind']),
    tool('wait','Silent wait for a plugin job. Timeout never renews or cancels.',job|{'seconds':seconds},['job']),
    tool('wait_batch','Collect 1–8 plugin jobs, optionally until first terminal result.',dict(jobs={'type':'array','items':strtype},seconds=seconds,any_done={'type':'boolean'}),['jobs']),
    *[tool(op,'AGY / DSH plugin job metadata. No automatic action.',job,['job']) for op in ('result','observe','recover')]
])
tools.extend(native.register(tool))
def failed_launch(path,reason):
    # Invalidate unused grants even if the launcher failed before creating a member.
    try:guard.abandon(path.name)
    finally:
        atomic_text(path/'result',reason)

def controller(a):
    inherited=os.environ.get('CODEX_THREAD_ID')
    requested=a.get('controller_thread',inherited)
    if not requested or (inherited and requested!=inherited):raise ValueError('controller mismatch')
    return requested

def reconcile_cancel(path):
    # Called only after Windows has confirmed no local process remains.
    for f in (path/'output').glob('*/status.json'):
        if f.is_symlink() or f.parent.is_junction() or f.resolve().parent.parent!=(path/'output').resolve():continue
        info=json.loads(f.read_text('utf8'))
        if info.get('state') in ('running','prepared','blocked','interrupted'):
            info.update(state='cancelled')
            save(f,info)
    with db() as c:
        for mid, in c.execute('select mid from members where job=?',(path.name,)).fetchall():
            row=c.execute("select info from events where job=? and mid=? and json_extract(info,'$.state') is not null order by rowid desc limit 1",(path.name,mid)).fetchone()
            if row and json.loads(row[0])['state'] in ('running','prepared','blocked','interrupted'):
                c.execute('insert into events values(?,?,?,?)',(path.name,mid,time.time(),dumps({'state':'cancelled'})))
    guard.confirm_cancel(path.name)
    atomic_text(path/'result','cancelled')

def worker(path):
    state=path/'result'
    tmp=path/'plan.tmp'
    try:
        from managed import ProcessTree
        script,manifest=sys.stdin.buffer.read().decode('utf8').split('\n',1)
        if script not in ('dispatch.py','parallel.py','agy.py'):raise ValueError()
        tmp.write_text(manifest,'utf8')
        args=[sys.executable,'-B',skill/'scripts'/script,tmp,'--out',path/'output' if script!='agy.py' else path/'output'/'agy','--execute','--confirmed']
        with tempfile.TemporaryFile() as err:
            p=subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=err)
            tree=ProcessTree(p)
            try:
                while p.poll() is None:
                    if (path/'cancel').exists():
                        try:p.wait(timeout=3)
                        except subprocess.TimeoutExpired:
                            tree.kill()
                            p.wait(timeout=5)
                        break
                    time.sleep(.2)
                with guard.reader() as c:cancelled=guard.get(c,path.name)['reason']=='cancelled'
                if cancelled:
                    if tree.empty():reconcile_cancel(path)
                    else:atomic_text(state,'exit_pending')
                elif p.returncode:
                    err.seek(max(0,err.tell()-8192))
                    save(path/'error.json',dict(exit=p.returncode,diagnostics=diagnostic.codes(err.read())))
                    failed_launch(path,'failed')
                else:atomic_text(state,'finished')
            finally:tree.close()
    except Exception as exc:
        save(path/'error.json',dict(diagnostics=[type(exc).__name__]))
        failed_launch(path,'worker_failed')
    finally:tmp.unlink(missing_ok=True)
def call(name,a):
    spec=next(x['inputSchema'] for x in tools if x['name']==name)
    if name=='lcc_route':
        for field,choices in route_options.items():
            if field in a or field=='kind':
                if not isinstance(a.get(field),str) or a[field] not in choices:
                    raise PublicInputError(field+' 可选值为 '+', '.join(sorted(choices)))
        if 'coupled' in a and type(a['coupled']) is not bool:raise PublicInputError('coupled 需要布尔值')
        models=a.get('available',[])
        if not isinstance(models,list) or not all(isinstance(m,str) and m.strip() for m in models):
            raise PublicInputError('available 需要非空字符串组成的数组')
    if set(a)-spec['properties'].keys() or set(spec['required'])-a.keys():raise ValueError()
    for k,v in a.items():
        t=spec['properties'][k]
        if t['type']=='string' and (not isinstance(v,str) or not v.strip() or 'enum' in t and v not in t['enum']):raise ValueError()
    if name=='lcc_route':return routing.route(**a)
    if name=='lcc_direct':return dict(job=direct_record(a['title'],a['text']))
    if name in ('lcc_wait','lcc_wait_batch','lcc_observe','lcc_result','lcc_recover'):
        ids=a.get('jobs',[a.get('job')])
        if not isinstance(ids,list) or not 1<=len(ids)<=8 or not all(re.fullmatch('[0-9a-f]{24}',x) and (base/x).is_dir() for x in ids):raise ValueError()
        if name.startswith('lcc_wait'):
            if type(a.get('any_done',False)) is not bool:raise ValueError()
            for rid in set(ids):guard.count_wait(rid)
            return jobs.wait([base/x for x in ids],a.get('seconds',240),a.get('any_done',False),True)
        row=jobs.plugin_job(base/ids[0],name[4:])
        row.pop('worker_report',None) # Artifact bodies stay local, including private jobs.
        return row
    if name=='lcc_dashboard':
        if a.get('view')=='web':launch(True);return {'requested':'web'}
        return {'url':panel(),'expires_seconds':90}
    if name=='lcc_prepare':
        j=json.loads(a['manifest'])
        arr=j if isinstance(j,list) else [j]
        if not 1<=len(arr)<=8 or a['platform']=='AGY' and isinstance(j,list):raise ValueError()
        for m in arr:validate(a['platform'],m,mcp=True,batch=isinstance(j,list))
        if isinstance(j,list) and (len({m['id'].lower() for m in arr})!=len(arr) or any(m['mode']=='swarm' for m in arr)):raise ValueError()
        script='agy.py' if a['platform']=='AGY' else ('parallel.py' if isinstance(j,list) else 'dispatch.py')
        for key in list(plans):
            if plans[key][0]<time.time():plans.pop(key)
        rid=secrets.token_hex(12)
        many=len(arr)>1 or arr[0]['mode']=='swarm'
        preview=dict(plan=rid,platform=a['platform'],title=safe(a['title']),jobs=[{k:m[k] for k in ('id','model','effort','mode','members','format') if k in m} for m in arr])
        if 'bounded_seconds' in a:
            n=a['bounded_seconds']
            if a['platform']!='AGY' or type(n)!=int or not 1<=n<=7200:raise ValueError()
            preview.update(bounded_seconds=n)
        plans[rid]=(time.time()+900,script,dict(a),many,preview)
        return preview
    if name=='lcc_choices':
        if not isinstance(a['plans'],list) or not 1<=len(a['plans'])<=4:raise ValueError()
        return {'choices':[plans[k][4] for k in a['plans'] if plans[k][0]>time.time()]}
    if name=='lcc_beat':
        guard.check(a['job'],True,controller(a))
        return {'supervised':True}
    if name=='lcc_dispatch':
        if a['confirmed'] is not True:raise ValueError()
        rid=a['plan']
        expiry,script,plan,many,_=plans[rid]
        if time.time()>expiry:
            plans.pop(rid)
            raise ValueError()
        owner=controller(a)
        j=json.loads(plan['manifest'])
        path=base/rid
        path.mkdir(parents=True)
        plans.pop(rid)
        view=a.get('view','panel')
        env=os.environ|dict(LUMI_RUN=rid,LUMI_TITLE=plan['title'],LUMI_VIEW=view)
        items=[(plan['platform'],item.get('id','agy'),item) for item in (j if isinstance(j,list) else [j])]
        try:guard.grant(rid,items,controller=owner,bounded=plan.get('bounded_seconds',0))
        except Exception:
            atomic_text(path/'result','approval_failed')
            raise
        proc=None
        try:
            proc=subprocess.Popen([sys.executable,'-B',__file__,'worker',path],env=env,cwd=path,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=0x08000000)
            with proc.stdin as pipe:pipe.write((script+'\n'+plan['manifest']).encode('utf8'))
        except Exception:
            failed_launch(path,'launch_failed' if proc is None else 'launch_uncertain')
            raise
        try:show=view=='panel' and display_policy(many)['show_panel']
        except Exception:show=False
        return dict(job=rid,output=str(path/'output'),show_panel=show,primary_tool='lcc_center' if show else None,display_scope='once_per_batch')
    rid=a.get('job')
    path=base/rid if rid and re.fullmatch('[a-f0-9]{24}',rid) else None
    if name=='lcc_cancel':
        if not path or not path.is_dir() or (path/'result').exists():raise ValueError()
        guard.control('cancel',rid)
        (path/'cancel').touch()
        return {'requested':rid}
    h=history(rid)
    if name=='lcc_usage':return {k:next((m for m in h['meters'] if m['kind']==k),None) for k in ['Spacetime','AGY']}
    if not rid:return [dict(id=j['id'],title=j['title'],members=len(j['members'])) for j in h['jobs'][:20]]
    j=next((j for j in h['jobs'] if j['id']==rid),None)
    if name=='lcc_status':
        result=(path/'result').read_text() if path and (path/'result').exists() else None
        return dict(result=result,members=[m|next((e for e in reversed(j['events']) if e['id']==m['id'] and 'state' in e),{}) for m in j['members']] if j else [],found=bool(j))
    mid=a.get('member','Lumi')
    if not j or j['private'] or config()['privacy'] or mid not in ['Lumi']+[m['id'] for m in j['members']]:
        raise PublicInputError('需要已有可见任务及有效成员。单人直接完成请使用 lcc_direct。')
    event(rid,mid,decision=a.get('decision','主控记录'),note=safe(a['text'])[:1500])
    return {'recorded':True}
write_lock=threading.Lock()
def send(req,response):
    with write_lock:print(dumps(dict(jsonrpc='2.0',id=req.get('id') if isinstance(req,dict) else None,**response)),flush=True)
def waiter(req):
    try:
        p=req['params']
        result={'content':[{'type':'text','text':dumps(call(p['name'],p.get('arguments',{})))}]}
    except Exception:result={'isError':True,'content':[{'type':'text','text':'Wait unavailable'}]}
    send(req,dict(result=result))
def serve():
    for line in sys.stdin.buffer:
        req={}
        try:
            req=json.loads(line)
            if 'id' not in req:continue
            method=req['method']
            if method=='initialize':
                version=req['params']['protocolVersion']
                result=dict(protocolVersion=version if version in ('2024-11-05','2025-03-26','2025-06-18','2025-11-25') else '2025-06-18',capabilities={'tools':{},'resources':{}},serverInfo=dict(name='lumi',version='4.1.0-rc.1'))
            elif method=='tools/list':result={'tools':tools}
            elif method=='resources/list':result={'resources':[resource,native.resource]}
            elif method=='resources/templates/list':result={'resourceTemplates':[]}
            elif method=='resources/read' and req['params']['uri']==resource['uri']:
                result={'contents':[dict(uri=resource['uri'],mimeType=resource['mimeType'],text=Path(__file__).with_name('choose.html').read_text('utf8'))]}
            elif method=='resources/read' and req['params']['uri']==native.resource['uri']:
                result={'contents':[dict(uri=native.resource['uri'],mimeType=native.resource['mimeType'],text=native.page())]}
            elif method=='ping':result={}
            elif method=='tools/call':
                p=req['params']
                if p.get('name') in ('lcc_wait','lcc_wait_batch'):
                    threading.Thread(target=waiter,args=(req,),daemon=True).start()
                    continue
                try:
                    if p['name'] in ('lcc_center','lcc_view','lcc_action'):
                        result=native.invoke(p['name'],p.get('arguments',{}))
                    else:
                        value=call(p['name'],p.get('arguments',{}))
                        result={'content':[{'type':'text','text':dumps(value)}]}
                    if p['name']=='lcc_choices':result['structuredContent']=value
                except (guard.Blocked,PublicInputError) as e:
                    result={'isError':True,'content':[{'type':'text','text':str(e)}]}
                except Exception as e:result={'isError':True,'content':[{'type':'text','text':type(e).__name__+' · Check plan, consent, job and privacy. Files/write/resume use standard adapter.'}]}
            else:raise ValueError()
            response={'result':result}
        except Exception:response={'error':{'code':-32601,'message':'Invalid request or method'}}
        send(req,response)
if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='worker':worker(Path(sys.argv[2]))
    else:serve()
