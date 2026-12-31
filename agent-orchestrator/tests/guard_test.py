"""Offline fault injection. No model CLI, no real guard database."""
import sys,os,tempfile,json,time,threading,datetime,subprocess,concurrent.futures
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.parent/'scripts'))
import guard as g
from managed import managed
def deny(fn):
    try:fn()
    except g.Blocked:return
    raise AssertionError('expected rejection')
with tempfile.TemporaryDirectory() as tmp:
    g.ROOT=Path(tmp)
    log=g.ROOT/'quota'
    g.source=lambda:str(log)
    def signal(v=10,age=0):
        a=dict(used_percent=v,resets_at=time.time()+999)
        log.write_text(json.dumps(dict(type='event_msg',timestamp=datetime.datetime.fromtimestamp(time.time()-age,datetime.timezone.utc).isoformat(),payload=dict(type='token_count',rate_limits=dict(limit_id='codex',primary=a,secondary=a)))))
    signal()
    task={'model':'dummy'}
    def seed(run,away=0):
        os.environ['LUMI_RUN']=run
        g.grant(run,[('DSH','a',task),('AGY','b',task)],away)
    def permit():return g.Permit('DSH','a',task)
    deny(permit().claim)
    seed('one')
    deny(g.Permit('DSH','a',{}).claim)
    def race(_):
        try:permit().claim();return 1
        except g.Blocked:return 0
    with concurrent.futures.ThreadPoolExecutor(6) as pool:assert sum(pool.map(race,range(6)))==1
    g.check('one',True)
    deny(permit().claim)
    signal(100)
    deny(g.Permit('AGY','b',task).claim)
    signal()
    deny(lambda:g.check('one',True))
    seed('pause')
    g.control('pause');g.control('unlock')
    deny(permit().claim)
    seed('stale')
    signal(age=200);deny(permit().claim)
    signal()
    seed('missing');log.write_text('bad');deny(permit().claim)
    signal()
    seed('away',1);deny(lambda:g.check('away',True))
    time.sleep(1.1);deny(permit().claim)
    for name in ['stop','quota','lost']:
        seed(name)
        p=permit()
        childfile=g.ROOT/(name+'.pid')
        code="import subprocess,sys,time; p=subprocess.Popen([sys.executable,'-c','import time;time.sleep(40)']);open(sys.argv[1],'w').write(str(p.pid));time.sleep(40)"
        try:
            with managed(p,[sys.executable,'-B','-c',code,str(childfile)],10) as proc:
                for _ in range(80):
                    if childfile.exists() and childfile.stat().st_size:break
                    time.sleep(.05)
                pid=int(childfile.read_text())
                if name=='stop':g.control('stop')
                if name=='quota':signal(100)
                if name=='lost':g.TTL=1;g.START=1
                if name=='lost':
                    with g.db() as c:c.execute("UPDATE grants SET ttl=1 WHERE run='lost'")
                proc.wait(5)
        except g.Blocked as e:assert str(e)==dict(stop='emergency',quota='quota_exhausted',lost='lost_controller')[name],e
        else:raise AssertionError(name)
        p.finish('blocked')
        import ctypes
        time.sleep(.15)
        assert not ctypes.windll.kernel32.OpenProcess(0x1000,False,pid),'orphan'
        if name=='stop':g.control('unlock')
        signal()
        deny(g.Permit('AGY','b',task).claim)
    print('PASS grant, replay, quota, stale, corrupt, concurrency, pause, expiry, emergency and child cleanup')




