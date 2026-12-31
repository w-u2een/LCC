import os,sqlite3,json,time,secrets,re,hashlib,sys,subprocess,threading
from pathlib import Path
from contextlib import contextmanager
ROOT=Path(os.environ.get('LUMI_HOME') or Path(os.environ.get('LOCALAPPDATA') or Path.home()/'AppData'/'Local')/'LumiCommandCenter').expanduser()
if not ROOT.is_absolute():raise ValueError('LUMI_HOME must be absolute')
BASE=Path(__file__).resolve().parent
NAMES='Nova Astra Lyra Orion Vega Sirius Celeste Altair Elara Atlas Aurora Sol Estelle Cosmo Selene Aster Iris Hazel Willow Clover Fern Ivy Olive Maple River Sky Flora Aspen Sage Rowan Cedar Dawn Aria Elio Mira Noelle Eden Vera Elise Clara Theo Luca Felix Hugo Julian Finn Ellis Leon Aether Echo Rune Zephyr Sylvie Eira Nox Lux Nyx Freya Kai Rhea Juno Cassian Althea Seren'.split()
DEFAULT={'launch':'smart','privacy':False,'refresh':60,'names':NAMES,'meters':False}
def config():
    try:return DEFAULT|json.loads((ROOT/'settings.json').read_text('utf-8-sig'))
    except FileNotFoundError:return DEFAULT.copy()
def dumps(x):return json.dumps(x,ensure_ascii=False,allow_nan=False)
def safe(t):
    t=re.sub(r'''(?i)(["'](?:password|token|api[_-]?key|secret|access_token)["']\s*:\s*)(["'])(?:\\.|(?!\2).)*\2''',
             lambda m:m[1]+m[2]+'[hidden]'+m[2],str(t))
    return re.sub(r'(?im)(?:bearer\s+|\bsk-|(?:password|token|api[_-]?key|secret)\s*[:=]\s*)[^\s,;]+','[hidden]',str(t))[:500000]
@contextmanager
def db():
    ROOT.mkdir(exist_ok=True,parents=True)
    c=sqlite3.connect(ROOT/'history.db',timeout=4)
    try:
        c.executescript("""CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,title TEXT,stamp REAL,hidden INT);
        CREATE TABLE IF NOT EXISTS members(job TEXT,mid TEXT,name TEXT,meta TEXT,PRIMARY KEY(job,mid));
        CREATE TABLE IF NOT EXISTS events(job TEXT,mid TEXT,t REAL,info TEXT);
        CREATE INDEX IF NOT EXISTS timeline ON events(job,t);
        CREATE TABLE IF NOT EXISTS docs(job TEXT,mid TEXT,kind TEXT,body TEXT,PRIMARY KEY(job,mid,kind));
        CREATE TABLE IF NOT EXISTS meters(t REAL,kind TEXT,info TEXT);""")
        c.execute('BEGIN IMMEDIATE')
        yield c
        c.commit()
    finally:c.close()
def key(path):return hashlib.sha256(str(Path(path).resolve()).lower().encode()).hexdigest()[:16]
def attach_goal(meta):
    goal=os.environ.get('LUMI_GOAL','').strip()
    if goal and not config()['privacy']:
        meta['goal']=safe(goal)[:160]

def add(job,mid,title,role,model,effort,mode,platform,stamp=None,parent='Lumi',alias=None,prior=None):
    opt=config()
    with db() as c:
        c.execute('insert or ignore into jobs values(?,?,?,?)',(job,safe(title)[:100],stamp or time.time(),opt['privacy']))
        existing=c.execute('select meta from members where job=? and mid=?',(job,mid)).fetchone()
        if existing:
            if c.execute("select 1 from events where job=? and mid=? and json_extract(info,'$.expected')=1",(job,mid)).fetchone():
                meta=json.loads(existing[0])
                meta.update(model=model,effort=effort,mode=mode,platform=platform)
                c.execute('update members set meta=? where job=? and mid=?',(dumps(meta),job,mid))
            return
        first=not c.execute("select 1 from members where job=?",(job,)).fetchone()
        used={r[0].casefold() for r in c.execute('select name from members where job=?',(job,))}
        recent={r[0] for r in c.execute('select name from members order by rowid desc limit 16')}
        pool=[n for n in opt['names'] if re.fullmatch(r'[\w -]{1,24}',n) and n.casefold() not in used|{'lumi'}]
        if prior:
            prev=c.execute('select name from members where job=? and mid=?',prior).fetchone()
            if prev:alias=prev[0]
        if not alias or alias.casefold() in used|{'lumi'}:alias=secrets.choice([n for n in pool if n not in recent] or pool or ['Star-'+secrets.token_hex(3)])
        meta=dict(role=safe(role)[:90],model=model,effort=effort,mode=mode,platform=platform,parent=parent)
        if first:attach_goal(meta)
        c.execute('insert into members values(?,?,?,?)',(job,mid,alias,dumps(meta)))
        return first
class PublicInputError(ValueError):
    """Only fixed guidance, never include caller data."""

def direct_record(title,text):
    if not all(isinstance(s,str) and s.strip() for s in (title,text)):
        raise PublicInputError('direct 需要非空标题和记录。')
    job=secrets.token_hex(12)
    with db() as c:
        if config()['privacy']:raise PublicInputError('隐私模式下无法记录。')
        now=time.time()
        c.execute('insert into jobs values(?,?,?,0)',(job,safe(title.strip())[:100],now))
        info=dict(decision='主控记录',note=safe(text.strip())[:1500],mode='direct')
        c.execute('insert into events values(?,?,?,?)',(job,'Lumi',now,dumps(info)))
    return job

def check_note(c,job,mid,decision):
    if config()['privacy'] or not c.execute('select 1 from jobs where id=? and hidden=0',(job,)).fetchone():
        raise PublicInputError('private or unknown job · note 需要已有可见任务。单人直接完成请用 lcc_direct 或 control.py direct。')
    members={k:json.loads(v) for k,v in c.execute('select mid,meta from members where job=?',(job,))}
    if mid!='Lumi' and mid not in members:raise ValueError('unknown member')
    if decision!='采纳':return
    selected=set(members) if mid=='Lumi' else {mid}
    if not selected:raise ValueError('empty team')
    for key in list(selected):
        m=members[key]
        if m['mode']=='swarm' and m.get('parent')=='Lumi':
            children={k for k,v in members.items() if v.get('parent')==key}
            selected.update(children)
            if not children:raise ValueError('missing team')
    for key in selected:
        row=c.execute("""SELECT info FROM events WHERE job=? AND mid=? AND json_extract(info,'$.state')
                    IS NOT NULL ORDER BY t DESC,rowid DESC LIMIT 1""",(job,key)).fetchone()
        last=json.loads(row[0]) if row else {}
        if last.get('state')!='completed':raise ValueError('unverified result')
        m=members[key]
        if m['mode']=='swarm' and m.get('parent')=='Lumi':
            count=sum(v.get('parent')==key for v in members.values())
            if count!=last.get('members') or not last.get('usage_complete'):
                raise ValueError('unverified team')
        if mid=='Lumi' and last.get('batch_size',0)>sum(v.get('parent')=='Lumi' for v in members.values()):
            raise ValueError('missing members')

def event(job,mid,when=None,**data):
    with db() as c:
        if 'note' in data or 'decision' in data:
            check_note(c,job,mid,data.get('decision'))
            if 'note' in data:
                if not isinstance(data['note'],str) or not data['note'].strip():raise ValueError('empty note')
                data['note']=safe(data['note'])[:1500]
        if c.execute('select 1 from jobs where id=?',(job,)).fetchone():
            c.execute('insert into events values(?,?,?,?)',(job,mid,when or time.time(),dumps(data)))
def doc(job,mid,kind,value):
    with db() as c:
        if c.execute('select 1 from jobs where id=? and hidden=0',(job,)).fetchone() and not config()['privacy']:
            c.execute('insert or replace into docs values(?,?,?,?)',(job,mid,kind,safe(value)))
@contextmanager
def read_db():
    file=ROOT/'history.db'
    if not file.exists():
        with db():pass
    c=sqlite3.connect(file.resolve().as_uri()+'?mode=ro',uri=True,timeout=4)
    try:
        c.execute('BEGIN')
        yield c
    finally:c.close()

def history(job_id=None):
    with read_db() as c:
        jobs=[]
        query=c.execute('select * from jobs where id=?',(job_id,)) if job_id else c.execute('select * from jobs order by stamp desc limit 150')
        for job,title,stamp,hidden in query:
            members=[dict(id=m,name=n,**json.loads(d)) for m,n,d in c.execute('select mid,name,meta from members where job=?',(job,))]
            ev=[dict(id=m,t=t,**json.loads(d)) for m,t,d in c.execute('select mid,t,info from events where job=? order by t,rowid',(job,))]
            jobs.append(dict(id=job,title=title,start=stamp,members=members,events=ev,private=hidden))
        meters=[dict(t=t,kind=k,data=json.loads(d)) for t,k,d in c.execute('select * from meters order by t desc limit 500')]
        return dict(jobs=jobs,meters=meters,settings=config())
def record(job,mid,state,when=None):
    data={k:state[k] for k in ('state','phase','last_tool','seconds','started','usage','diagnostics','calls','wall_seconds','members','batch_size','usage_complete','host','sample_window','source_changed','stream_warnings','protection','round','changed','delivery') if k in state}
    if state.get('tools'):data['tools']=state['tools']
    event(job,mid,when,**data)
def archive(job,mid,dest,state):
    if config()['privacy']:return
    dest=Path(dest).resolve()
    if (dest/'answer.md').is_file():
        with db() as c:c.execute("delete from docs where job=? and mid=? and kind='公开回复片段'",(job,mid))
    for kind in ('answer.md','index.html','image.svg','answer.txt','draft.txt','partial.txt'):
        f=dest/kind
        if f.is_file() and f.resolve().parent==dest and f.stat().st_size<500000:doc(job,mid,kind,f.read_text('utf8',errors='replace'))
    ws=dest/'workspace'
    inputs=state.get('input_files')
    if not isinstance(inputs,list) or not all(isinstance(x,str) for x in inputs):return
    excluded={name.casefold() for name in inputs}
    if state.get('write') and ws.is_dir() and not ws.is_junction() and not ws.is_symlink() and ws.resolve().parent==dest:
        for f in list(ws.iterdir())[:30]:
            if re.search(r'(?i)(credential|password|secret|token|private|api[-_]?key)',f.name) or f.name.casefold() in excluded or f.is_symlink() or f.is_junction():continue
            if f.suffix.lower() in ('.html','.md','.txt','.svg','.json','.css','.js','.py','.pdf','.png','.jpg') and f.is_file() and f.resolve().parent==ws and not f.name.startswith('.'):
                if f.stat().st_nlink!=1:continue
                if f.stat().st_size<500000 and f.suffix.lower() not in ('.pdf','.png','.jpg'):doc(job,mid,'workspace/'+f.name,f.read_text('utf8',errors='replace'))
                else:doc(job,mid,'workspace/'+f.name,str(f.stat().st_size)+' bytes · 仅保留文件信息')
def swarm(job,mid,report):
    for s in report['sessions'][1:]:
        i=key(s['id'])
        add(job,i,'Swarm','子任务',','.join(s.get('routes',[])) or 'DSH','', 'swarm','DSH',parent=mid)
        event(job,i,state=(s['end'] or 'unknown') if s.get('complete') else 'evidence_missing',
              usage=s['usage'],usage_complete=s.get('complete',False),tools=s['tools'],summary=True)
    if report['tasks'] and not config()['privacy']:event(job,mid,board=report['tasks'])
def display_policy(multi=False):
    pref=config()['launch']
    show=pref=='always' or (pref=='smart' and bool(multi))
    return dict(preference=pref,show_panel=show,primary_tool='lcc_center' if show else None)
def launch(open_view=False):
    subprocess.Popen([sys.executable,'-B',str(BASE/'server.py'),'show' if open_view else 'serve'],cwd=BASE,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=0x08000000 if os.name=='nt' else 0)
def running_service():
    if os.name!='nt':return False
    import msvcrt
    with open(ROOT/'service2.lock','a+b') as handle:
        try:msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:return True
        msvcrt.locking(handle.fileno(),msvcrt.LK_UNLCK,1)
        return False

def reserve(job,title,items):
    if not job or not isinstance(items,list) or not 2<=len(items)<=8:raise ValueError('invalid batch')
    ids=set()
    for item in items:
        mid=item['id']
        if not re.fullmatch(r'[a-zA-Z0-9_-]{1,48}',mid) or mid.lower() in ids|{'lumi'}:raise ValueError('duplicate or invalid member')
        if item['platform'] not in ('AGY','DSH') or not all(isinstance(item.get(k),str) and item[k] for k in ('model','mode','role')):raise ValueError('incomplete member')
        ids.add(mid.lower())
    with db() as c:
        c.execute('insert into jobs values(?,?,?,?)',(job,safe(title)[:100],time.time(),config()['privacy']))
        pool=[n for n in config()['names'] if n.lower()!='lumi']
        recent={r[0] for r in c.execute('select name from members order by rowid desc limit 16')}
        for m in items:
            name=secrets.choice([n for n in pool if n not in recent] or pool or ['Star-'+secrets.token_hex(5)])
            pool=[n for n in pool if n.casefold()!=name.casefold()]
            meta=dict(role=safe(m['role'])[:90],model=m['model'],effort=m.get('effort'),mode=m['mode'],platform=m['platform'],parent='Lumi')
            if m is items[0]:attach_goal(meta)
            c.execute('insert into members values(?,?,?,?)',(job,m['id'],name,dumps(meta)))
            c.execute('insert into events values(?,?,?,?)',(job,m['id'],time.time(),dumps(dict(state='prepared',expected=True))))
    if config()['launch']!='silent' and not running_service():launch(False)

def settle(job):
    with db() as c:
        ids=c.execute("select distinct mid from events where job=? and json_extract(info,'$.expected')=1",(job,)).fetchall()
        if not ids:raise ValueError('no reserved roster')
        states={}
        for mid, in ids:
            status=c.execute("select json_extract(info,'$.state') from events where job=? and mid=? and json_extract(info,'$.state') is not null order by rowid desc limit 1",(job,mid)).fetchone()[0]
            if status in ('prepared','running'):
                status='unreported'
                try:
                    if str(BASE.parent/'scripts') not in sys.path:sys.path.insert(0,str(BASE.parent/'scripts'))
                    import guard
                    if ROOT!=guard.ROOT or not (ROOT/'guard31.db').exists():raise ValueError()
                    with guard.db() as g:
                        row=g.execute("SELECT state FROM permits WHERE run=? AND mid=?",(job,mid.lower())).fetchone()
                        if row and row[0] in ('blocked','interrupted'):status='blocked'
                except Exception:pass
                c.execute('insert into events values(?,?,?,?)',(job,mid,time.time(),dumps({'state':status})))
            states[mid]=status
        return states

def hook(op,dest=None,state=None,**kw):
    try:
        job=os.environ.get('LUMI_RUN')
        if not job:return
        mid=Path(dest).name
        if op=='begin':
            title=os.environ.get('LUMI_TITLE') or kw.get('title') or '协作任务'
            role=kw.get('role') or os.environ.get('LUMI_ROLE') or mid
            prev=kw.get('resume')
            first=add(job,mid,title,role,state['model'],state.get('effort'),state['mode'],kw['platform'],prior=(key(Path(prev).parent),Path(prev).name) if prev else None)
            if os.getenv('LUMI_SAVE_PROMPT')=='1':doc(job,mid,'prompt',kw.get('prompt',''))
            record(job,mid,state)
            if first or not running_service():
                k=config()['launch']
                if k!='silent' and (k in ('always','smart') or config()['meters']):launch(bool(first) and os.getenv('LUMI_VIEW')=='web' and display_policy(kw.get('many') or state['mode']=='swarm' or os.getenv('LUMI_MULTI')=='1')['show_panel'])
        if op=='update':
            record(job,mid,state)
            if state['state'] not in ('running','prepared'):
                archive(job,mid,dest,state)
        if op=='stream':
            event(job,mid,tool=kw['tool'],state='running')
        if op=='text' and not config()['privacy']:doc(job,mid,'公开回复片段',kw['text'])
        if op=='report' and len(kw['report']['sessions'])>1:swarm(job,mid,kw['report'])
    except Exception as e:print('LCC skipped:',type(e).__name__,file=sys.stderr)
