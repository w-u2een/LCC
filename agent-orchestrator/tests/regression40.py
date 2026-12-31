import sys,os,tempfile,json,unittest,io
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import workspace as ws,guard,jobs,batch,events,host_usage
from manifest import validate
from monitor import save

class Test40(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.r=Path(tmp.name)
        self.root=self.r/'src'
        self.root.mkdir()
        self.out=self.r/'out'
        self.copy=self.out/'workspace'
        self.copy.mkdir(parents=True)
        self.j=dict(mode='single',model='demo-high',effort='high',prompt='x',files=['a','b'],writes=['a','b'],root=str(self.root))
        (self.root/'a').write_text('old')
        self.base=ws.bind(self.j)
        ws.stage(self.j,self.copy,self.base)
        (self.copy/'a').write_text('new')
        (self.copy/'b').write_text('new')
    def publish(self,check=lambda:None):
        return ws.publish(self.j,self.copy,self.base,self.out,check)
    def test_write(self):
        self.assertEqual(self.publish(),2)
        self.assertEqual((self.out/'originals/a').read_text(),'old')
        self.assertEqual((self.root/'b').read_text(),'new')
    def test_conflict(self):
        (self.root/'a').write_text('human')
        self.assertRaises(ValueError,self.publish)
        self.assertEqual((self.root/'a').read_text(),'human')
    def test_copy(self):
        self.j['delivery']='copy'
        self.assertEqual(self.publish(),2)
        self.assertEqual((self.root/'a').read_text(),'old')
    def test_escape(self):
        for n in ('../a','x:y','c:/temp','/foo','.env.local','.git/config','CON','a.','a/../b'):
            self.assertRaises(ValueError,ws.path,self.root,n)
    def test_hardlink(self):
        os.link(self.root/'a',self.root/'d')
        self.assertRaises(ValueError,ws.bind,self.j)
    def test_scope(self):
        (self.copy/'x').write_text('bad')
        self.assertRaises(ValueError,self.publish)
    def test_delete(self):
        (self.copy/'a').unlink()
        self.assertRaises(ValueError,self.publish)
    def test_stop_rollback(self):
        def stop():
            if (self.root/'b').exists():raise guard.Blocked('stop')
        self.assertRaises(guard.Blocked,self.publish,stop)
        self.assertFalse((self.root/'b').exists())
        self.assertEqual((self.root/'a').read_text(),'old')
    def test_lock(self):
        with ws.locks(self.root,['a'],self.r/'locks'):
            with self.assertRaises(FileExistsError):
                with ws.locks(self.root,['A'],self.r/'locks'):pass
    def test_review(self):
        self.assertRaises(ValueError,validate,'AGY',self.j|{'mode':'review'})
        self.assertRaises(ValueError,validate,'AGY',self.j,mcp=True)
    def test_batch_collision(self):
        self.assertRaises(ValueError,batch.parse,{'one':self.j,'two':self.j})
    def test_wait(self):
        save(self.out/'status.json',dict(state='running'))
        self.assertTrue(jobs.wait([self.out],0)['expired'])
        save(self.out/'status.json',dict(state='completed',artifact='answer.md'))
        (self.out/'answer.md').write_text('x'*5000)
        self.assertTrue(jobs.inspect_job(self.out)['truncated'])
        self.assertFalse(jobs.wait([self.out,self.r],1,True)['expired'])
    def test_resume(self):
        save(self.out/'status.json',dict(state='completed',conversation='1'*36,scope=ws.scope(self.j),model=self.j['model'],round=1))
        j=self.j|dict(resume=str(self.out))
        self.assertEqual(ws.binding(j)['round'],2)
        self.assertRaises(ValueError,ws.binding,j|dict(writes=[]))
        save(self.out/'status.json',dict(state='completed',conversation='1'*36,scope=ws.scope(self.j),model=self.j['model'],round=2))
        self.assertRaises(ValueError,ws.binding,j)
    def test_stream(self):
        class Child:
            stdout=io.BytesIO(b'{"event":"result","result":{"status":"SUCCESS"}}\n')
            stderr=io.BytesIO(b'x'*100000)
            def wait(self):pass
        result,err=events.collect(Child(),self.out,{})
        self.assertEqual(len(err),65536)
        self.assertEqual(json.loads(result)['status'],'SUCCESS')
    def test_mcp(self):
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'market/plugins/lumi-command-center'))
        import lumi
        key='a'*24
        plugin=self.r/key
        target=plugin/'output'/'agy'
        target.mkdir(parents=True)
        with patch.object(lumi,'base',self.r),patch.object(guard,'ROOT',self.r):
            self.assertEqual(lumi.call('lcc_route',dict(kind='test'))['model'],'gemini-helium-xhigh')
            self.assertTrue(lumi.call('lcc_wait',dict(job=key,seconds=0))['expired'])
            (plugin/'result').write_text('finished')
            save(target/'status.json',dict(state='completed',artifact='answer.md'))
            (target/'answer.md').write_text('private')
            self.assertFalse(lumi.call('lcc_wait_batch',dict(jobs=[key],seconds=0))['expired'])
            self.assertNotIn('worker_report',lumi.call('lcc_result',dict(job=key)))
            self.assertRaises(ValueError,lumi.call,'lcc_observe',dict(job='../bad'))
    def test_measure(self):
        import benchmark
        r=benchmark.summarize([dict(task='a',strategy='lead',accepted=v,host_tokens=20) for v in (False,True)])
        self.assertEqual(r['lead']['host_tokens_per_accepted'],40)
        self.assertIsNone(r['lead']['worker_tokens_per_accepted'])
    def test_meter(self):
        self.assertIsNone(host_usage.delta('unknown',{}))
    def test_bounded(self):
        with patch.object(guard,'ROOT',self.r),patch.object(guard,'source',return_value='fake'),patch.object(guard,'quota',return_value=''),patch.dict(os.environ,LUMI_RUN='run'):
            items=batch.parse({'one':self.j})
            self.assertRaises(guard.Blocked,guard.grant,'run',items,bounded=600,expected={'one':'wrong'})
            guard.grant('run',items,bounded=600,expected={'one':guard.digest('AGY',self.j)})
            self.assertRaises(guard.Blocked,guard.check,'run',True)
            with guard.db() as c:c.execute('UPDATE grants SET beat=beat-300,tick=tick-300')
            guard.check('run')
            guard.count_wait('run')
            self.assertEqual(guard.status()['runs']['run']['waits'],1)
            with patch.object(guard,'quota',return_value='quota_stale'):
                self.assertRaises(guard.Blocked,guard.Permit('AGY','one',self.j).claim)
            with guard.db() as c:c.execute('UPDATE grants SET ttl=100')
            self.assertRaises(guard.Blocked,guard.check,'run')
if __name__=='__main__':unittest.main(verbosity=2)

