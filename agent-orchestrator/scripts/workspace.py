"""Explicit file sets. The provider works in a mirror, only declared files can be published."""
import hashlib,json,os,re,tempfile,contextlib
from pathlib import Path
from materials import fingerprint
from monitor import save

def plain(f):
    if f.is_symlink() or f.is_junction() or (f.exists() and not f.is_dir() and
            (not f.is_file() or f.stat().st_nlink!=1)):
        raise ValueError('linked or special file')

def path(root,name):
    if not isinstance(name,str) or not name or '\\' in name:raise ValueError('relative / path required')
    f=root
    for part in name.split('/'):
        if (not part or part.endswith((' ','.')) or Path(part).is_reserved() or
            re.search(r'[:*?"<>|\x00-\x1f~]',part) or
            re.search(r'(?i)^(\.git|\.env|\.ssh|\.codex|\.local|\.npmrc|\.aws)|credential|password|secret|private.key|\.pem$|\.pfx$|^id_rsa',part)):
            raise ValueError('unsafe name')
        f=f/part
        plain(f)
    if f.is_dir():raise ValueError('list individual files')
    return f

def identity(f):
    plain(f)
    return list(fingerprint(f)) if f.exists() else None

def bind(j):
    root=Path(j['root'])
    if not root.is_absolute() or not root.is_dir() or root==root.parent or '..' in root.parts:
        raise ValueError('absolute project directory required')
    for ancestor in (root,*root.parents):plain(ancestor)
    if not root.drive or root.drive.startswith(chr(92)):raise ValueError('local drive required')
    names=j['files']
    edits=j.get('writes',[])
    if not isinstance(names,list) or not 1<=len(names)<=500 or not isinstance(edits,list) or not set(edits)<=set(names):
        raise ValueError('invalid file scope')
    checks={k:identity(path(root,k)) for k in names}
    if len(set(k.casefold() for k in names))!=len(names):raise ValueError('duplicate')
    if any(not v and k not in edits for k,v in checks.items()):raise ValueError('missing input')
    if sum(v[0] for v in checks.values() if v)>64*1024**2:raise ValueError('oversized input')
    return dict(root=str(root.resolve()),checks=checks)

def stage(j,ws,baseline):
    if baseline!=bind(j):raise ValueError('changed inputs')
    for name,value in baseline['checks'].items():
        f=path(ws,name)
        f.parent.mkdir(exist_ok=True,parents=True)
        if value:
            with f.open('xb') as out:out.write(path(Path(j['root']),name).read_bytes())
    if scan(ws)!= {k:v for k,v in baseline['checks'].items() if v}:raise ValueError('copy mismatch')

def scan(ws):
    plain(ws)
    if not ws.is_dir():raise ValueError('missing workspace')
    found={}
    for folder,dirs,files in ws.walk(on_error=raise_error):
        for k in dirs:plain(folder/k)
        for k in files:
            name=(folder/k).relative_to(ws).as_posix()
            found[name]=identity(path(ws,name))
    return found

def raise_error(e):raise e

def atomic(f,data,expected):
    f.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=f.parent,delete=False) as tmp:
        temp=Path(tmp.name)
        tmp.write(data)
    try:
        if identity(f)!=expected:raise ValueError('source conflict')
        if expected is None:os.rename(temp,f) # Windows refuses replacement
        else:os.replace(temp,f)
    finally:temp.unlink(missing_ok=True)

@contextlib.contextmanager
def locks(root,names,folder):
    """Stable lock files. Kernel releases byte locks even on abrupt exit."""
    import msvcrt
    folder.mkdir(parents=True,exist_ok=True)
    with contextlib.ExitStack() as stack:
        for name in sorted(names,key=str.casefold):
            key=hashlib.sha256(str((root/name).resolve()).casefold().encode()).hexdigest()
            f=folder/(key+'.lck')
            plain(f)
            h=stack.enter_context(f.open('a+b'))
            h.seek(0)
            try:msvcrt.locking(h.fileno(),msvcrt.LK_NBLCK,1)
            except OSError as exc:raise FileExistsError('write_locked') from exc
        yield

def publish(j,ws,baseline,out,check):
    current=scan(ws)
    before=baseline['checks']
    diff=[k for k in sorted(set(before)|set(current)) if before.get(k)!=current.get(k)]
    save(out/'changes.json',dict(before=before,after=current,changed=diff))
    if not set(diff)<=set(j.get('writes',[])) or any(k not in current for k in diff):
        raise ValueError('scope violation or deletion')
    if not diff and j.get('writes') and j.get('delivery','direct')=='direct':raise ValueError('no change')
    if sum(current[k][0] for k in diff)>32*1024**2:raise ValueError('oversized changes')
    root=Path(baseline['root'])
    if j.get('delivery','direct')=='copy' or not j.get('writes'):return len(diff)
    if bind(j)!=baseline:raise ValueError('source conflict')
    changed=[]
    try:
        for name in diff:
            check()
            f=path(root,name)
            data=path(ws,name).read_bytes()
            if [len(data),hashlib.sha256(data).hexdigest()]!=current[name]:raise ValueError('stale change')
            if before[name]:
                backup=out/'originals'/name
                backup.parent.mkdir(parents=True,exist_ok=True)
                with backup.open('xb') as h:h.write(f.read_bytes())
                if identity(backup)!=before[name]:raise ValueError('source conflict')
            atomic(f,data,before[name])
            changed.append(name)
        check()
    except Exception:
        for name in reversed(changed):
            try:
                f=path(root,name)
                if identity(f)!=current[name]:continue
                if before[name]:atomic(f,(out/'originals'/name).read_bytes(),current[name])
                else:f.unlink()
            except (ValueError,OSError):pass
        save(out/'rollback.json',dict(check_manually=changed))
        raise
    return len(diff)

def scope(j):
    return hashlib.sha256(json.dumps([j.get(k) for k in ('root','files','writes','delivery','model','mode','role')],sort_keys=True).encode()).hexdigest()

def binding(j):
    data=bind(j) if 'root' in j else {}
    if 'resume' in j:
        folder=Path(j['resume'])
        plain(folder)
        if not folder.is_absolute():raise ValueError('absolute prior job directory required')
        status=folder/'status.json'
        data['status']=identity(status)
        old=json.loads(status.read_text('utf8'))
        cid=old.get('conversation','')
        if (old.get('state') not in ('completed','failed','timeout','recovered_draft') or old.get('model')!=j['model']
            or old.get('scope')!=scope(j) or old.get('round',0)>=2 or not re.fullmatch(r'[a-f0-9-]{36}',cid)):
            raise ValueError('incompatible prior job')
        data.update(conversation=cid,round=old.get('round',0)+1,prior=scan(folder/'workspace'))
    return data

