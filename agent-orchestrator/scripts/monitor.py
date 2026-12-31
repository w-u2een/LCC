import json,sys,os,time
from pathlib import Path

def atomic_text(path,text):
    import tempfile
    path=Path(path)
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf8',dir=path.parent,delete=False) as h:
        tmp=Path(h.name)
        h.write(text)
    try:
        for n in range(5):
            try:os.replace(tmp,path);return
            except PermissionError:
                if n==4:raise
                time.sleep(.02*(n+1))
    finally:tmp.unlink(missing_ok=True)

def save(path,obj):
    path=Path(path)
    atomic_text(path,json.dumps(obj,ensure_ascii=False,indent=2))

if __name__=='__main__':
    root=Path(sys.argv[1])
    for p in sorted(root.glob('*/status.json')):
        r=json.loads(p.read_text('utf8'))
        print(p.parent.name,r['state'],(round(time.time()-r['started'],1) if r.get('started') and r['state']=='running' else r.get('seconds')),r.get('session'),r.get('last_tool'),r.get('usage'))
