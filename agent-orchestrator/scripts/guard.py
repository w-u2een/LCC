"""Local safety interlock. Only an explicit controller action grants or renews."""
import argparse,contextlib,datetime,hashlib,json,math,os,re,sqlite3,time
from pathlib import Path

ROOT=Path(os.environ.get('LUMI_HOME') or Path(os.environ.get('LOCALAPPDATA') or Path.home()/'AppData'/'Local')/'LumiCommandCenter').expanduser()
if not ROOT.is_absolute():raise ValueError('LUMI_HOME must be absolute')
TTL=120
START=45
class Blocked(RuntimeError):pass

def require(value,why):
    if not value:raise Blocked(why)

def digest(platform,job,materials=None):
    if platform=='AGY' and materials is None and ('root' in job or 'resume' in job):
        from workspace import binding
        materials=binding(job)
    if platform=='DSH' and materials is None:
        from materials import binding
        materials=binding(job)
    return hashlib.sha256(json.dumps(['3.2',platform,job,materials],sort_keys=True,allow_nan=False).encode()).hexdigest()

def stopped():
    try:(ROOT/'STOP.latched').stat()
    except FileNotFoundError:return False
    except OSError:return True
    return True

@contextlib.contextmanager
def latch_lock():
    # Serialize only the final resume, latch creation and removal. No DB wait here.
    import msvcrt
    ROOT.mkdir(parents=True,exist_ok=True)
    with open(ROOT/'stop.lock','a+b') as handle:
        deadline=time.monotonic()+2
        while True:
            try:
                msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
                break
            except OSError:
                if time.monotonic()>=deadline:raise
                time.sleep(.01)
        try:yield
        finally:msvcrt.locking(handle.fileno(),msvcrt.LK_UNLCK,1)

def latch():
    with latch_lock():
        with (ROOT/'STOP.latched').open('ab') as f:
            if not f.tell():f.write(b'STOP\n')
            f.flush()
            os.fsync(f.fileno())

def source(tid=None):
    if tid is None:tid=os.environ.get('CODEX_THREAD_ID','')
    require(re.fullmatch('[0-9a-fA-F-]{36}',tid),'controller_missing')
    files=list((Path.home()/'.codex/sessions').rglob('rollout-*-'+tid+'.jsonl'))
    require(len(files)==1,'session_missing')
    return str(files[0])

def quota(path):
    try:
        with open(path,'rb') as f:
            f.seek(max(0,os.fstat(f.fileno()).st_size-4194304))
            lines=f.read().splitlines()
        for line in reversed(lines):
            if b'"rate_limits"' not in line:continue
            e=json.loads(line)
            p=e.get('payload',{})
            if e.get('type')!='event_msg' or p.get('type')!='token_count':continue
            r=p.get('rate_limits')
            if not r:return 'quota_unknown'
            if r.get('limit_id')!='codex':continue
            now=time.time()
            stamp=datetime.datetime.fromisoformat(e['timestamp']).timestamp()
            for key in ('primary','secondary'):
                v=r[key]['used_percent']
                if type(v) not in (float,int):return 'quota_unknown'
                if v>=100:return 'quota_exhausted'
                reset=r[key]['resets_at']
                if type(reset) not in (int,float) or not math.isfinite(reset):return 'quota_unknown'
                if not 0<=v<100 or reset<=now:return 'quota_unknown'
            return '' if -3<=now-stamp<=150 else 'quota_stale'
    except Exception:pass
    return 'quota_unknown'

@contextlib.contextmanager
def db(timeout=2):
    ROOT.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(ROOT/'guard31.db',timeout=timeout)
    c.row_factory=sqlite3.Row
    try:
        c.execute('BEGIN IMMEDIATE')
        c.execute("CREATE TABLE IF NOT EXISTS collections(run TEXT PRIMARY KEY, waits INTEGER DEFAULT 0, beats INTEGER DEFAULT 0)")
        c.execute("CREATE TABLE IF NOT EXISTS gate(id INTEGER PRIMARY KEY,action TEXT)")
        c.execute("INSERT OR IGNORE INTO gate VALUES(1,'open')")
        c.execute("CREATE TABLE IF NOT EXISTS grants(run TEXT PRIMARY KEY,owner TEXT,beat REAL,tick REAL,ttl INTEGER,away INTEGER,reason TEXT)")
        c.execute("CREATE TABLE IF NOT EXISTS permits(run TEXT,mid TEXT,hash TEXT,state TEXT,changed REAL,PRIMARY KEY(run,mid))")
        yield c
        c.commit()
    finally:c.close()

@contextlib.contextmanager
def reader():
    if not (ROOT/'guard31.db').exists():
        with db():pass
    c=sqlite3.connect(ROOT/'guard31.db',timeout=.4)
    c.row_factory=sqlite3.Row
    try:
        c.execute('PRAGMA query_only=ON')
        yield c
    finally:c.close()

def gate(c):
    return 'stop' if stopped() else c.execute('SELECT action FROM gate').fetchone()[0]
def get(c,run):
    row=c.execute('SELECT * FROM grants WHERE run=?',(run,)).fetchone()
    require(row,'missing_grant')
    return row

def failed_marker(run):
    return ROOT/'failed-starts'/hashlib.sha256(run.encode()).hexdigest()

def abandon_member(run,mid,reason='launch_failed'):
    """A local launch error cannot revoke unrelated workers."""
    with db() as c:
        c.execute("UPDATE permits SET state=?,changed=? WHERE run=? AND mid=? AND state='ready'",
                  (reason,time.time(),run,mid.lower()))

def confirm_cancel(run):
    """Only the owning launcher calls this after verified local process-tree exit."""
    with db() as c:
        require(get(c,run)['reason']=='cancelled','not_cancelled')
        c.execute("UPDATE permits SET state='cancelled',changed=? WHERE run=? AND state IN ('running','interrupted','ready','blocked')",
                  (time.time(),run))

def pending_quota(run):
    check(run)
    with reader() as c:row=get(c,run)
    if row['away']==2:return quota(row['owner'])
    return ''

def abandon(run):
    # A process that never claimed its permit cannot leave it reusable.
    try:
        with db() as c:
            if c.execute("SELECT 1 FROM permits WHERE run=? AND state='ready'",(run,)).fetchone():
                revoke(c,run,'launch_failed')
    except (sqlite3.Error,OSError):
        path=failed_marker(run)
        path.parent.mkdir(parents=True,exist_ok=True)
        path.touch()

def reason(r,quota_result=None):
    if stopped():return 'emergency'
    if r['reason']:return r['reason']
    if failed_marker(r['run']).exists():return 'launch_failed'
    age=time.time()-r['beat']
    elapsed=time.monotonic()-r['tick']
    if min(age,elapsed)<0 or abs(age-elapsed)>5:return 'clock_changed'
    if max(age,elapsed)>=r['ttl']:return 'deadline' if r['away'] else 'lost_controller'
    if r['away']:return ''
    return quota(r['owner']) if quota_result is None else quota_result

def revoke(c,run,why):
    c.execute("UPDATE grants SET reason=? WHERE run=? AND reason=''",(why,run))
    c.execute("UPDATE permits SET state='blocked', changed=? WHERE run=? AND state='ready'",(time.time(),run))

def grant(run,items,away=0,controller=None,bounded=0,expected=None):
    require(not stopped(),'locked')
    require(re.fullmatch(r'[\w-]{1,96}',run) and 1<=len(items)<=8,'invalid_batch')
    require(not away or 1<=away<=7200,'invalid_deadline')
    require(type(bounded) is int and 0<=bounded<=7200 and not (bounded and away),'invalid_window')
    if bounded:require(all(a=='AGY' for a,_,_ in items),'agy_only')
    rows=[]
    for platform,mid,job in items:
        require(platform in ('DSH','AGY') and re.fullmatch(r'[a-zA-Z0-9_-]{1,48}',mid) and mid.lower()!='lumi','invalid_member')
        require(not away or job.get('mode')!='swarm','unbounded_swarm')
        rows.append((run,mid.lower(),digest(platform,job),'ready',time.time()))
    if expected is not None:
        require({mid:stamp for _,mid,stamp,_,_ in rows}=={mid.lower():v for mid,v in expected.items()},'preview_changed')
    owner=source() if controller is None else source(controller)
    issue=quota(owner)
    require(not issue,'quota_refresh_required' if issue=='quota_stale' else (issue or 'quota_not_ready'))
    with db() as c:
        require(gate(c)=='open','locked')
        c.execute("INSERT INTO grants VALUES(?,?,?,?,?,?,'')",(run,owner,time.time(),time.monotonic(),bounded or away or TTL,2 if bounded else int(bool(away))))
        c.executemany("INSERT INTO permits VALUES(?,?,?,?,?)",rows)

def check(run,renew=False,controller=None):
    require(not stopped(),'emergency')
    with reader() as c:r=get(c,run)
    why=reason(r)
    if not renew and not why:return
    if renew and not why:
        owner=source() if controller is None else source(controller)
        require(not r['away'] and r['owner']==owner,'renew_denied')
    with db() as c:
        current=get(c,run)
        why=why or reason(current,'')
        if why:revoke(c,run,why)
        elif renew:
            require(gate(c)=='open','renew_denied')
            c.execute('INSERT INTO collections(run,beats) VALUES(?,1) ON CONFLICT(run) DO UPDATE SET beats=beats+1',(run,))
            c.execute('UPDATE grants SET beat=?,tick=? WHERE run=?',(time.time(),time.monotonic(),run))
    require(not why,why)

def _invalidate(c):
    c.execute("UPDATE permits SET state='blocked',changed=? WHERE state='ready'",(time.time(),))
    c.execute("UPDATE grants SET reason='emergency' WHERE reason='' AND run IN (SELECT run FROM permits WHERE state IN ('running','blocked','interrupted'))")

def control(action,run=None):
    require(action in ('stop','pause','unlock','cancel'),'bad_action')
    if action=='stop':
        latch()
        try:
            with db(timeout=.15) as c:
                c.execute("UPDATE gate SET action='stop'")
                _invalidate(c)
        except (sqlite3.Error,OSError):
            return {'ok':True,'latched':True,'database_pending':True}
        return {'ok':True,'latched':True,'database_pending':False}
    with db() as c:
        if action=='cancel':
            get(c,run)
            revoke(c,run,'cancelled')
        elif action=='pause':
            require(gate(c)!='stop','stopped')
            c.execute("UPDATE gate SET action='pause'")
            c.execute("UPDATE permits SET state='blocked',changed=? WHERE state='ready'",(time.time(),))
        else:
            with latch_lock():
                prior=gate(c)
                require(prior!='open','not_locked')
                if prior=='stop':_invalidate(c)
                c.execute("UPDATE gate SET action='open'")
                c.commit()  # Never clear the marker until old grants are durably invalid.
                (ROOT/'STOP.latched').unlink(missing_ok=True)
    return {'ok':True}

def count_wait(run):
    try:
        with db(timeout=.1) as c:
            get(c,run)
            c.execute('INSERT INTO collections(run,waits) VALUES(?,1) ON CONFLICT(run) DO UPDATE SET waits=waits+1',(run,))
    except (Blocked,sqlite3.Error,OSError):pass

def status():
    try:
        with reader() as c:
            action=gate(c)
            metrics={k:(w,b) for k,w,b in c.execute('SELECT run,waits,beats FROM collections')} if c.execute("SELECT 1 FROM sqlite_master WHERE name='collections'").fetchone() else {}
            rows=c.execute("""SELECT g.*,sum(p.state IN ('running','interrupted')) active,
                sum(p.state='ready') waiting FROM grants g JOIN permits p USING(run)
                GROUP BY run ORDER BY active DESC,waiting DESC,beat DESC LIMIT 200""").fetchall()
    except (sqlite3.Error,OSError):
        if stopped():return dict(action='stop',runs={},unavailable=True)
        raise
    out={}
    for r in rows:
        why=r['reason']
        if r['active'] or r['waiting']:
            why=reason(r)
            if why and not stopped() and not r['reason']:
                with db() as c:revoke(c,r['run'],why)
        # Only the owner finishing after process cleanup can clear an active record.
        waits,beats=metrics.get(r['run'],(0,0))
        out[r['run']]=dict(waits=waits,beats=beats,beat=r['beat'],expires=r['beat']+r['ttl'],away=r['away'],reason=why,
                           active=r['active'],waiting=0 if why else r['waiting'],
                           exit_pending=r['active'] if why else 0)
    return dict(action='stop' if stopped() else action,runs=out)

class Permit:
    def __init__(self,platform,mid,job,materials=None,workspace=None,overlay=None):
        self.platform=platform
        self.job=job
        self.workspace=workspace
        self.overlay=overlay
        self.run=os.environ.get('LUMI_RUN','')
        self.mid=mid.lower()
        if platform=='AGY' and ('root' in job or 'resume' in job):
            from workspace import binding
            materials=binding(job)
        self.materials=materials
        self.hash=digest(platform,job,materials)
        self.claimed=False
        self.started=False
    def verify(self):
        if self.platform=='AGY' and self.materials:
            from workspace import binding,scan
            require(binding(self.job)==self.materials,'materials_changed')
            if self.workspace:
                require(scan(self.workspace)=={k:v for k,v in self.materials['checks'].items() if v},'copy_changed')
        if self.platform!='DSH':return
        from materials import binding
        try:
            current=binding(self.job,self.workspace)
            require(digest('DSH',self.job,current)==self.hash,'materials_changed')
            if self.overlay:
                path,content=self.overlay
                require(not path.is_symlink() and path.read_bytes()==content,'configuration_changed')
        except (OSError,ValueError,KeyError,StopIteration) as exc:
            raise Blocked('materials_changed') from exc
    def claim(self):
        require(self.run,'missing_grant')
        self.verify()
        check(self.run)
        with reader() as rc:
            row=get(rc,self.run)
            if row['away']==2:
                issue=quota(row['owner'])
                require(not issue,'quota_refresh_required' if issue=='quota_stale' else 'quota_not_ready')
        with db() as c:
            r=get(c,self.run)
            require(gate(c)=='open' and not reason(r,''),'locked')
            require(r['away'] or time.time()-r['beat']<START,'fresh_heartbeat_required')
            cur=c.execute("UPDATE permits SET state='running',changed=? WHERE run=? AND mid=? AND hash=? AND state='ready'",
                          (time.time(),self.run,self.mid,self.hash))
            require(cur.rowcount==1,'not_approved_or_spent')
        self.claimed=True
    def release(self,proc):
        # Serialize resume with the stop latch. The suspended process cannot submit yet.
        import ctypes
        self.verify()
        check(self.run)
        with reader() as rc:
            row=get(rc,self.run)
            if row['away']==2:
                issue=quota(row['owner'])
                require(not issue,'quota_refresh_required' if issue=='quota_stale' else 'quota_not_ready')
        with db() as c, latch_lock():
            r=get(c,self.run)
            require(self.claimed and not self.started and gate(c)=='open' and not reason(r,''),'locked')
            require(r['away'] or time.time()-r['beat']<START,'fresh_heartbeat_required')
            self.started=True
            require(ctypes.windll.ntdll.NtResumeProcess(ctypes.c_void_p(int(proc._handle)))==0,'resume_failed')
    def finish(self,state):
        if self.claimed:
            with db() as c:
                c.execute("UPDATE permits SET state=?,changed=? WHERE run=? AND mid=? AND state IN ('running','interrupted')",(state,time.time(),self.run,self.mid))
            self.claimed=False

def main():
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['approve','beat','pause','stop','cancel','unlock','status'])
    p.add_argument('--dsh',action='append',default=[])
    p.add_argument('--agy',nargs=2,action='append',default=[],metavar=('MID','FILE'))
    p.add_argument('--bounded',type=int,default=0,help='Fixed AGY execution window, no heartbeat or renewal')
    p.add_argument('--seconds',type=int)
    p.add_argument('--max-jobs',type=int)
    p.add_argument('--explicit-unattended-no-money-cap',action='store_true')
    a=p.parse_args()
    run=os.getenv('LUMI_RUN','')
    if a.action=='approve':
        from manifest import validate
        items=[]
        for f in a.dsh:
            j=json.loads(Path(f).read_text('utf-8-sig'))
            for m in (j if isinstance(j,list) else [j]):validate('DSH',m,batch=isinstance(j,list))
            items.extend(('DSH',m['id'],m) for m in (j if isinstance(j,list) else [j]))
        for mid,f in a.agy:
            m=json.loads(Path(f).read_text('utf-8-sig'))
            validate('AGY',m)
            items.append(('AGY',mid,m))
        if a.explicit_unattended_no_money_cap:
            require(a.seconds and a.max_jobs and len(items)<=a.max_jobs<=8,'explicit_limits_required')
        else:require(a.seconds is None and a.max_jobs is None,'explicit_consent_required')
        grant(run,items,a.seconds or 0,bounded=a.bounded)
    elif a.action=='beat':check(run,True)
    elif a.action=='status':print(json.dumps(status()))
    else:
        result=control(a.action,run)
        if result.get('database_pending'):print('STOP latched. Database cleanup pending. Verify process exit.')

if __name__=='__main__':main()
