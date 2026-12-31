"""Batch CLI for AGY. One approved immutable manifest per member, at most two running."""
import argparse,concurrent.futures,json,os,re,sys,subprocess
from pathlib import Path
import guard,jobs,host_usage,diagnostic
from manifest import validate
from workspace import bind
from monitor import save
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'dashboard'))
import ledger

def parse(items):
    if not isinstance(items,dict) or not 1<=len(items)<=8:raise ValueError('1..8 members')
    names=set()
    reads=set()
    writes=set()
    for mid,job in items.items():
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,48}',mid) or mid.casefold() in names|{'lumi','con','prn','aux','nul'} or Path(mid).is_reserved():
            raise ValueError('invalid id')
        names.add(mid.casefold())
        validate('AGY',job)
        if 'root' in job:
            root=Path(bind(job)['root'])
            inputs={str(root/x).casefold() for x in job['files']}
            edits={str(root/x).casefold() for x in job.get('writes',[])}
            if (inputs&writes) or (edits&reads):raise ValueError('overlap, use separate stages')
            reads.update(inputs)
            writes.update(edits)
    return [('AGY',mid,j) for mid,j in items.items()]

def main():
    p=argparse.ArgumentParser()
    p.add_argument('manifest',type=Path)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--bounded',type=int,required=True)
    p.add_argument('--confirmed',metavar='PREVIEW_DIGEST')
    a=p.parse_args()
    items=parse(json.loads(a.manifest.read_text('utf-8-sig')))
    if not 1<=a.bounded<=7200:raise ValueError('invalid deadline')
    run=os.environ['LUMI_RUN']
    dest=a.out.resolve()
    stamps=[(mid,guard.digest(platform,j)) for platform,mid,j in items]
    code=guard.digest('batch',[run,str(dest),a.bounded,stamps])
    if not a.confirmed:
        print(json.dumps(dict(preview=code,members=[dict(id=m,model=j['model'],mode=j['mode'],writes=j.get('writes',[])) for _,m,j in items])))
        return
    if code!=a.confirmed:raise ValueError('preview changed')
    if dest.exists():raise ValueError('output already exists')
    owner=guard.source()
    try:guard.grant(run,items,bounded=a.bounded,expected=dict(stamps))
    except guard.Blocked as exc:
        print(json.dumps(dict(completed=False,state='blocked',diagnostics=[str(exc)],started=0)))
        raise SystemExit(1)
    initial=host_usage.sample(owner)
    many=len(items)>1
    try:
        dest.mkdir(parents=True,exist_ok=False)
        if many:
            os.environ['LUMI_MULTI']='1'
            ledger.reserve(run,os.environ.get('LUMI_TITLE','LCC Lead'),[dict(id=m,role=j.get('role',m),model=j['model'],effort=j['effort'],mode=j['mode'],platform='AGY') for _,m,j in items])
        def start(item):
            _,mid,j=item
            f=dest/(mid+'.json')
            row={'state':'unreported','protection':'bounded'}
            try:
                issue=guard.pending_quota(run)
                if issue:raise guard.Blocked('quota_refresh_required' if issue=='quota_stale' else issue)
                save(f,j)
                r=subprocess.run([sys.executable,'-B',Path(__file__).with_name('agy.py'),f,'--out',dest/mid,'--execute','--confirmed'],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
                row.update(jobs.inspect_job(dest/mid,'observe'))
                if not r.returncode and row['state']=='completed':return mid,row
                if row['state'] in ('pending','running','completed','prepared'):row['state']='unreported'
                row.update(exit=r.returncode)
                row['diagnostics']=row.get('diagnostics') or diagnostic.codes(r.stderr)
            except guard.Blocked as exc:
                row.update(state='blocked',diagnostics=[str(exc)])
            except Exception as exc:
                row.update(state='unreported',diagnostics=[type(exc).__name__])
            guard.abandon_member(run,mid)
            if 'quota_refresh_required' in row['diagnostics']:row.update(state='blocked',needs_new_batch=True)
            save(dest/(mid+'.error.json'),row)
            if not many:
                ledger.add(run,mid,os.environ.get('LUMI_TITLE','LCC Lead'),j.get('role',mid),j['model'],j['effort'],j['mode'],'AGY')
            ledger.record(run,mid,row)
            return mid,row
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            states=dict(pool.map(start,items))
        if many:
            recorded=ledger.settle(run)
        else:
            with ledger.db() as db:
                recorded=dict(db.execute("SELECT mid,json_extract(info,'$.state') FROM events WHERE job=? AND json_extract(info,'$.state') IS NOT NULL ORDER BY rowid",(run,)))
        ok=all(r['state']=='completed' for r in states.values()) and (recorded==dict.fromkeys(states,'completed'))
        window={}
        report=dict(members=states,recorded=recorded,completed=ok,
                    host=host_usage.delta(owner,initial,window),sample_window=window,
                    replan=[k for k,v in states.items() if v.get('needs_new_batch')])

        save(dest/'batch-result.json',report)
        print(json.dumps(report))
        if not ok:raise SystemExit(1)
    finally:guard.abandon(run)
if __name__=='__main__':main()

