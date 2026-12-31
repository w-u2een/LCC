"""Isolated integration regressions for 4.0.1. No provider calls."""
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import os,sys,tempfile,unittest,io,subprocess,json,time,contextlib,sqlite3,threading
root=Path(__file__).resolve().parents[2]
scripts=root/'agent-orchestrator/scripts'
sys.path[:0]=[str(scripts),str(root/'agent-orchestrator/dashboard'),str(root/'market/plugins/lumi-command-center')]
import guard,workspace,managed,lumi,jobs,batch,server,ledger,agy_run,agy_output,host_usage,dispatch
from monitor import save
class Fix(unittest.TestCase):
    def setUp(self):
        s=contextlib.ExitStack()
        self.addCleanup(s.close)
        self.r=r=Path(s.enter_context(tempfile.TemporaryDirectory()))
        self.rid='a'*24
        for mod in (ledger,server,guard):
            s.enter_context(patch.object(mod,'ROOT',r))
        s.enter_context(patch.dict(os.environ,LUMI_HOME=str(r),LUMI_RUN=self.rid))
        s.enter_context(patch.object(guard,'quota',return_value=''))
        s.enter_context(patch.object(guard,'source',return_value=str(r/'log')))
        save(r/'settings.json',dict(launch='silent',privacy=False,meters=False))
        self.j=dict(model='demo-high',mode='review',effort='high',prompt='test')
        self.items=[('AGY',k,self.j) for k in ('a','b')]
    def test_sibling(self):
        guard.grant(self.rid,self.items,bounded=900)
        first=guard.Permit('AGY','a',self.j)
        first.claim()
        other=guard.Permit('AGY','b',self.j)
        with patch.object(agy_run,'_execute',side_effect=FileExistsError()):
            self.assertRaises(FileExistsError,agy_run.run,None,self.r,'x','demo','review','high',30,'answer',other)
        guard.check(self.rid)
        self.assertRaises(guard.Blocked,other.claim)
        first.finish('completed')
    def test_cancel(self):
        guard.grant(self.rid,[('AGY','agy',self.j)],bounded=600)
        guard.Permit('AGY','agy',self.j).claim()
        folder=self.r/self.rid
        out=folder/'output/agy'
        out.mkdir(parents=True)
        save(out/'status.json',dict(state='running'))
        ledger.add(self.rid,'agy','test','review','demo-high','high','review','AGY')
        ledger.event(self.rid,'agy',state='running')
        guard.control('cancel',self.rid)
        (folder/'cancel').touch()
        child=SimpleNamespace(poll=lambda:None,wait=lambda timeout:0)
        tree=SimpleNamespace(empty=lambda:True,close=lambda:None)
        with patch.object(sys,'stdin',SimpleNamespace(buffer=io.BytesIO(b'agy.py\n{}'))),patch.object(subprocess,'Popen',return_value=child),patch.object(managed,'ProcessTree',return_value=tree):
            lumi.worker(folder)
        self.assertEqual((folder/'result').read_text(),'cancelled')
        self.assertEqual(jobs.inspect_job(out)['state'],'cancelled')
        self.assertEqual(guard.status()['runs'][self.rid]['exit_pending'],0)
        self.assertEqual(ledger.history(self.rid)['jobs'][0]['events'][-1]['state'],'cancelled')
    def test_real_tree(self):
        child=subprocess.Popen([sys.executable,'-B','-c','import time;time.sleep(15)'])
        tree=managed.ProcessTree(child)
        try:
            self.assertFalse(tree.empty(.1))
            tree.kill()
            child.wait(4)
            self.assertTrue(tree.empty())
        finally:tree.close()
    def test_crash_unlock(self):
        cmd="import workspace,sys,os;from pathlib import Path;r=Path(sys.argv[1]);c=workspace.locks(r,['a'],r/'locks');c.__enter__();os._exit(0)"
        subprocess.run([sys.executable,'-B','-c',cmd,self.r],cwd=scripts,check=True)
        with workspace.locks(self.r,['A'],self.r/'locks'):pass
    def test_copy(self):
        (self.r/'a').write_text('start')
        job=dict(root=str(self.r),files=['a'])
        snap=workspace.bind(job)
        ws=self.r/'ws'
        ws.mkdir()
        workspace.stage(job,ws,snap)
        (self.r/'a').write_text('user edits')
        self.assertEqual(workspace.publish(job,ws,snap,self.r,lambda:None),0)
        self.assertEqual(workspace.publish(job|dict(writes=['a'],delivery='copy'),ws,snap,self.r,lambda:None),0)
        self.assertEqual((self.r/'a').read_text(),'user edits')
    def test_guard_busy(self):
        guard.grant(self.rid,self.items,bounded=900)
        ready=threading.Event()
        def lock():
            with contextlib.closing(sqlite3.connect(self.r/'guard31.db')) as c:
                c.execute('BEGIN EXCLUSIVE')
                ready.set()
                time.sleep(.52)
        t=threading.Thread(target=lock)
        t.start()
        self.assertTrue(ready.wait(3))
        managed.supervised_check(self.rid,time.monotonic()+4)
        t.join()
        with patch.object(guard,'stopped',return_value=True):
            self.assertRaises(guard.Blocked,managed.supervised_check,self.rid,time.monotonic()+1)
    def test_poll(self):
        with patch.object(server,'collect') as collect:
            with patch.object(server,'read_db',side_effect=AssertionError()):server.meter_cycle(0,dict(meters=False))
            server.meter_cycle(0,dict(meters=True),True)
            self.assertEqual({c.args[0] for c in collect.call_args_list},{'AGY','Spacetime'})
        with ledger.db():
            self.assertIn('jobs',ledger.history())
    def test_measure(self):
        a=dict.fromkeys(host_usage.FIELDS,100)|dict(at=1)
        with patch.object(host_usage,'sample',return_value=a):
            self.assertIsNone(host_usage.delta('',a))
            self.assertEqual(host_usage.delta('',a|dict(at=0))['total_tokens'],0)
    def trial(self,ids,expired=False):
        manifest=self.r/'manifest.json'
        save(manifest,{i:self.j for i in ids})
        dest=self.r/'out'
        args=['batch.py',str(manifest),'--out',str(dest),'--bounded','600']
        buf=io.StringIO()
        with patch.object(sys,'argv',args),contextlib.redirect_stdout(buf):batch.main()
        args+=['--confirmed',json.loads(buf.getvalue())['preview']]
        def fake(cmd,**kw):
            output=cmd[cmd.index('--out')+1]
            output.mkdir()
            mid=output.name
            permit=guard.Permit('AGY',mid,self.j)
            permit.claim()
            save(output/'status.json',dict(state='completed'))
            ledger.add(self.rid,mid,'test','review','demo-high','high','review','AGY')
            ledger.event(self.rid,mid,state='completed')
            permit.finish('completed')
            return SimpleNamespace(returncode=0)
        with patch.object(sys,'argv',args),patch.object(subprocess,'run',side_effect=fake),patch.object(guard,'pending_quota',return_value='quota_stale' if expired else ''),contextlib.redirect_stdout(io.StringIO()):
            if expired:self.assertRaises(SystemExit,batch.main)
            else:batch.main()
        return json.loads((dest/'batch-result.json').read_text())
    def test_single(self):self.assertTrue(self.trial(['one'])['completed'])
    def test_multi(self):self.assertTrue(self.trial(['a','b','c'])['completed'])
    def test_missing_quota(self):
        with patch.object(guard,'quota',return_value='quota_unknown'):
            with self.assertRaisesRegex(guard.Blocked,'quota_unknown'):
                guard.grant(self.rid,self.items,bounded=600)
        self.assertFalse(guard.status()['runs'])
    def test_stale(self):
        report=self.trial(['a'],True)
        self.assertEqual(report['replan'],['a'])
        self.assertFalse(report['completed'])
    def test_partial_archive(self):
        ledger.add(self.rid,'m','demo','test','demo','high','single','DSH')
        (self.r/'partial.txt').write_text('partial')
        ledger.archive(self.rid,'m',self.r,{})
        with ledger.read_db() as c:
            self.assertEqual(c.execute("SELECT body FROM docs WHERE kind='partial.txt'").fetchone()[0],'partial')
    def test_dsh_timeout(self):
        permit=SimpleNamespace(claimed=False,finish=lambda state:None)
        @contextlib.contextmanager
        def stopped(*args,**kw):
            raise guard.Blocked('timeout')
            yield
        state=dict(cwd=str(self.r),session='demo',after=2,mode='single')
        with patch.object(dispatch,'managed',stopped),patch.object(dispatch,'usage',return_value={'usage':{'input':3}}):
            dispatch.run((self.r,[],b'',state,15,1,permit))
        self.assertEqual(state['state'],'timeout')
        self.assertFalse(state['usage_complete'])
        self.assertEqual(state['usage']['input'],3)
    def test_end_to_end(self):
        src=self.r/'src'
        src.mkdir()
        (src/'a').write_text('old')
        j=self.j|dict(root=str(src),files=['a'],writes=['a'],mode='single')
        guard.grant(self.rid,[('AGY','agy',j)],bounded=600)
        permit=guard.Permit('AGY','agy',j)
        @contextlib.contextmanager
        def fake(permit,*args,**kwargs):
            permit.claim()
            (kwargs['cwd']/'a').write_text('edited')
            data=json.dumps(dict(event='result',result=dict(status='SUCCESS',response='done')))
            yield SimpleNamespace(stdout=io.BytesIO(('notice'+chr(10)+data).encode()),stderr=io.BytesIO(),wait=lambda:0,returncode=0,pid=12)
        with patch.object(agy_run,'managed',fake),patch.object(agy_run,'snapshot',return_value=set()),contextlib.redirect_stdout(io.StringIO()):
            rc=agy_run.run('fake',self.r/'run','test','demo-high','single','high',30,'answer',permit)
        self.assertEqual(rc,0)
        self.assertEqual((src/'a').read_text(),'edited')
        self.assertEqual(json.loads((self.r/'run/status.json').read_text())['stream_warnings'],1)
    def test_resume_draft(self):
        cid='a'*8+'-aaaa-aaaa-aaaa-'+'a'*12
        f=self.r/cid/'.system_generated/logs/transcript_full.jsonl'
        f.parent.mkdir(parents=True)
        f.write_text('{"type":"USER_INPUT","content":"old"}\n')
        with patch.object(agy_output,'BRAIN',self.r):
            n=agy_output.position(cid)
            with f.open('a') as h:
                for row in [dict(type='USER_INPUT',content='<USER_REQUEST>\nnext\n</USER_REQUEST>'),dict(model='demo',tool_calls=[dict(name='finish',args=dict(text='new'))])]:
                    h.write(json.dumps(row)+'\n')
            self.assertEqual(agy_output.transcript({cid},cid,'next','demo',self.r,'text',offset=n)[1],'new')
if __name__=='__main__':unittest.main(verbosity=2)
