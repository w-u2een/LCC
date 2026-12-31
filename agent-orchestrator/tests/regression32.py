"""Offline regression for LCC 3.2. All state, process tests and quota fixtures are local."""
import contextlib, datetime, io, json, os, runpy, sqlite3, subprocess, sys, tempfile, time, unittest
from pathlib import Path
from unittest.mock import patch

SKILL=Path(__file__).resolve().parents[1]
PLUGIN=SKILL.parent/'market/plugins/lumi-command-center'
sys.path[:0]=[str(SKILL/'scripts'),str(SKILL/'dashboard'),str(PLUGIN)]
import dispatch, guard, ledger, lumi, managed, usage, agy_run, materials, native
from provider_env import provider_env

DSH=dict(id='alpha',mode='single',model='demo/model',effort='low',prompt='test')
AGY=dict(mode='single',model='demo-low',effort='low',prompt='test')
INFO=dict(models={'demo/model':['low']},cli='D:/test.cmd',team=True)


class Offline(unittest.TestCase):
    def setUp(self):
        stack=contextlib.ExitStack()
        self.addCleanup(stack.close)
        self.root=Path(stack.enter_context(tempfile.TemporaryDirectory()))
        self.log=self.root/'quota.json'
        self.signal()
        stack.enter_context(patch.dict(os.environ,dict(LUMI_HOME=str(self.root),LUMI_RUN='test',LUMI_TITLE='demo')))
        for mod,k,v in [(guard,'ROOT',self.root),(ledger,'ROOT',self.root),(lumi,'base',self.root/'runs'),
                        (guard,'source',lambda *a:str(self.log)),(lumi,'plans',{})]:
            stack.enter_context(patch.object(mod,k,v))
        stack.enter_context(patch.object(ledger,'launch',side_effect=AssertionError('unexpected launch')))
        self.settings()

    def settings(self,private=False):
        (self.root/'settings.json').write_text(json.dumps(dict(launch='silent',privacy=private,meters=False)))

    def signal(self,reset=None):
        window=dict(used_percent=11,resets_at=time.time()+600 if reset is None else reset)
        self.log.write_text(json.dumps(dict(type='event_msg',
            timestamp=datetime.datetime.now(datetime.timezone.utc).isoformat(),
            payload=dict(type='token_count',rate_limits=dict(limit_id='codex',primary=window,secondary=window)))))

    def approve(self,j=DSH):
        guard.grant('test',[('DSH',j['id'],j)])

    def test_mutated_input(self):
        f=self.root/'input.md'
        f.write_text('first')
        job=DSH|dict(files=[str(f)])
        self.approve(job)
        f.write_text('second')
        permit=dispatch.prepare(job,self.root,INFO)[-1]
        self.assertRaises(guard.Blocked,permit.claim)

    def test_queued_copy_and_patch(self):
        f=self.root/'input.md'
        f.write_text('fixed')
        job=DSH|dict(files=[str(f)],write=True)
        self.approve(job)
        dest,_,_,state,_,_,permit=dispatch.prepare(job,self.root,INFO)
        self.assertEqual(state['input_files'],['input.md'])
        target=dest/'workspace/input.md'
        target.write_text('changed')
        self.assertRaises(guard.Blocked,permit.claim)
        target.write_text('fixed')
        permit.claim()
        (dest/'patch.yml').write_text('changed')
        self.assertRaises(guard.Blocked,permit.release,None)
        permit.finish('blocked')

    def test_directory_binding(self):
        job=DSH|dict(files=['x.txt'])
        for folder in ('a','b'):
            (self.root/folder).mkdir()
            (self.root/folder/'x.txt').write_text('identical')
        with contextlib.chdir(self.root/'a'):self.approve(job)
        with contextlib.chdir(self.root/'b'):
            self.assertRaises(guard.Blocked,guard.Permit('DSH','alpha',job).claim)

    def test_resume_binding(self):
        old=self.root/'old'
        ws=old/'workspace'
        ws.mkdir(parents=True)
        sid='12345678-1234-1234-1234-123456789abc'
        (old/'status.json').write_text(json.dumps(DSH|dict(session=sid,cwd=str(ws),state='completed',write=False)))
        items=[dict(id=sid,cwd=str(ws)),dict(seq=1)]
        job=DSH|dict(resume=str(old))
        with patch.object(usage,'rows',lambda _:iter(items)):
            self.approve(job)
            permit=dispatch.prepare(job,self.root,INFO)[-1]
            items.append(dict(seq=2))
            self.assertRaises(guard.Blocked,permit.claim)
            items.pop()
            (ws/'changed.md').write_text('new')
            self.assertRaises(guard.Blocked,permit.claim)

    def test_busy_stop_and_restart(self):
        self.approve()
        with guard.db():
            result=guard.control('stop')
            self.assertTrue(result['latched'] and result['database_pending'])
            self.assertTrue(guard.stopped())
        code="import sys,pathlib;sys.path.insert(0,sys.argv[1]);import guard;guard.ROOT=pathlib.Path(sys.argv[2]);assert guard.status()['action']=='stop'"
        subprocess.run([sys.executable,'-B','-c',code,str(SKILL/'scripts'),str(self.root)],check=True)
        self.assertRaises(guard.Blocked,guard.Permit('DSH','alpha',DSH).claim)
        guard.control('unlock')
        self.assertRaises(guard.Blocked,guard.Permit('DSH','alpha',DSH).claim)
        self.assertEqual(guard.status()['action'],'open')

    def test_busy_stop_terminates_local_child(self):
        self.approve()
        p=guard.Permit('DSH','alpha',DSH)
        with self.assertRaisesRegex(guard.Blocked,'emergency'):
            with managed.managed(p,[sys.executable,'-B','-c','import time;time.sleep(20)'],10) as child:
                with guard.db():
                    self.assertTrue(guard.control('stop')['database_pending'])
                    child.wait(5)
        self.assertIsNotNone(child.poll())
        p.finish('blocked')

    def test_status_does_not_claim_exit(self):
        self.approve()
        p=guard.Permit('DSH','alpha',DSH)
        p.claim()
        guard.control('cancel','test')
        for _ in range(2):
            rec=guard.status()['runs']['test']
            self.assertEqual((rec['active'],rec['exit_pending']),(1,1))
        p.finish('blocked')
        self.assertEqual(guard.status()['runs']['test']['active'],0)

    def test_reset_values(self):
        self.assertEqual(guard.quota(self.log),'')
        for value in (float('nan'),float('inf'),True,'never',0):
            self.signal(value)
            self.assertEqual(guard.quota(self.log),'quota_unknown')

    def test_child_environment(self):
        with patch.dict(os.environ,dict(UNRELATED_CREDENTIAL='sample',LUMI_SAVE_PROMPT='1',
                CODEX_THREAD_ID='sample',SPACETIME_API_KEY='sample',PYTHONPATH='sample')):
            for platform in ('AGY','DSH','reader','meter'):
                env=provider_env(platform)
                self.assertTrue('SYSTEMROOT' in {k.upper() for k in env})
                self.assertFalse(set(env)&{'UNRELATED_CREDENTIAL','LUMI_SAVE_PROMPT','CODEX_THREAD_ID','PYTHONPATH'})
                self.assertEqual('SPACETIME_API_KEY' in env,platform=='DSH')

    def add(self,job='test'):
        ledger.add(job,'alpha','demo','role','demo/model','low','single','DSH')

    def test_archive_fails_closed(self):
        self.add()
        ws=self.root/'workspace'
        ws.mkdir()
        for name in ('input.txt','result.md'):(ws/name).write_text('demo')
        ledger.archive('test','alpha',self.root,dict(write=True))
        with ledger.db() as c:self.assertEqual(c.execute('select count(*) from docs').fetchone()[0],0)
        ledger.archive('test','alpha',self.root,dict(write=True,input_files=['INPUT.txt']))
        with ledger.db() as c:self.assertEqual(c.execute('select kind from docs').fetchall(),[('workspace/result.md',)])
        self.assertNotIn('demo',ledger.safe('{"token":"demo"}'))

    def test_private_after_toggle(self):
        self.settings(True)
        self.add()
        self.settings(False)
        ledger.doc('test','alpha','answer.md','private')
        self.assertRaises(ValueError,ledger.event,'test','alpha',decision='待复核',note='example')
        self.assertRaises(ValueError,lumi.call,'lcc_report',dict(job='test',text='example'))
        with patch.object(sys,'argv',['control.py','note','--text','example']):
            self.assertRaises(SystemExit,runpy.run_path,str(SKILL/'dashboard/control.py'),run_name='__main__')
        with ledger.db() as c:
            for table in ('events','docs'):self.assertEqual(c.execute('select count(*) from '+table).fetchone()[0],0)

    def test_review_requires_evidence(self):
        self.add()
        review=dict(job='test',decision='采纳',text='checked')
        for state in ('prepared','running','unreported','failed','blocked','team_unverified','route_mismatch','evidence_missing'):
            ledger.event('test','alpha',state=state)
            self.assertRaises(ValueError,lumi.call,'lcc_review',review)
        ledger.event('test','alpha',state='completed',batch_size=2)
        self.assertRaises(ValueError,lumi.call,'lcc_review',review)
        ledger.event('test','alpha',state='completed',batch_size=1)
        self.assertTrue(lumi.call('lcc_review',review)['recorded'])

    def team(self,variant):
        job=DSH|dict(mode='swarm')
        plan=dispatch.prepare(job,self.root,INFO)
        def rows(key):
            if key=='main':
                yield dict(seq=1,type='team/mode',data=dict(enabled=True))
                for i in [1,2]:
                    if variant=='missing' and i==2:continue
                    yield dict(seq=i+1,type='subagent/catalog',data=dict(childId=str(i)))
                    yield dict(seq=i+3,type='team/task',data=dict(task=dict(id=str(i),status='completed')))
            src=dict(provider='demo',model='model')
            if key=='2' and variant=='wrong':src['model']='wrong'
            if key=='2' and variant=='unknown':src={}
            yield dict(seq=6,type='assistant/message',data=dict(usage=dict(inputTokens=2,outputTokens=5),message=dict(source=src)))
            yield dict(seq=7,type='turn/end',data=dict(reason=dict(kind='completed')))
            if variant=='truncated':raise ValueError()
        class Child:
            pid=123
            stdin=io.BytesIO()
            stdout=[] if variant=='no_session' else [json.dumps(dict(type='session',sessionId='main'))]
            stdout.append(json.dumps(dict(type='final',reason=dict(kind='completed'),text='demo')))
            stdout=io.BytesIO(('\n'.join(stdout)+'\n').encode())
            def wait(self):return 0
        with patch.object(dispatch,'managed',return_value=contextlib.nullcontext(Child())),patch.object(usage,'rows',rows),patch.object(dispatch,'hook'):
            return dispatch.run(plan)
    def test_no_session(self):self.assertEqual(self.team('no_session')['state'],'team_unverified')
    def test_missing_member(self):self.assertEqual(self.team('missing')['state'],'team_unverified')
    def test_missing_route(self):self.assertEqual(self.team('unknown')['state'],'team_unverified')
    def test_truncated_log(self):self.assertEqual(self.team('truncated')['state'],'team_unverified')
    def test_wrong_route(self):self.assertEqual(self.team('wrong')['state'],'route_mismatch')
    def test_valid_swarm(self):self.assertEqual(self.team('valid')['state'],'completed')

    def test_pricing(self):
        def rows(_):
            for i,n in enumerate([1000000,2000000,3000000],1):
                yield dict(seq=i,type='assistant/message',data=dict(usage=dict(inputTokens=n,outputTokens=0),
                           message=dict(source=dict(model='model',provider='demo'))))
            yield dict(seq=4,type='turn/end',data=dict(reason=dict(kind='completed')))
        rates=dict(standard=[1,0,0,0],threshold=1500000)
        with patch.object(usage,'rows',rows):
            partial=usage.usage('demo',rates=rates)
            self.assertIsNone(partial['estimate'])
            self.assertEqual(partial['usage']['input'],6000000)
            full=usage.usage('demo',rates=rates|{'long':[2,0,0,0]})
            self.assertEqual(full['estimate'],11)
            self.assertIsNone(full['actual'])

    def stage(self,platform,job):
        return lumi.call('lcc_prepare',dict(title='test',platform=platform,manifest=json.dumps(job)))['plan']

    def test_plan_validation(self):
        for j in [AGY|dict(mode='swarm'), AGY|dict(effort='high'), AGY|dict(timeout=1), AGY|dict(format='zip'),AGY|dict(id='a')]:
            self.assertRaises(ValueError,self.stage,'AGY',j)
        for j in [DSH|dict(write=True),DSH|dict(files=['x']),DSH|dict(id='Lumi'),[DSH,DSH],DSH|dict(extra=True)]:
            self.assertRaises(ValueError,self.stage,'DSH',j)
        self.assertEqual(lumi.plans,{})

    def test_mcp_failed_launch(self):
        with patch.dict(os.environ,{'CODEX_THREAD_ID':'test-owner'}):
            for platform,j in [('AGY',AGY),('DSH',DSH)]:
                rid=self.stage(platform,j)
                args=dict(plan=rid,confirmed=True)
                self.assertRaises(ValueError,lumi.call,'lcc_dispatch',args|dict(confirmed=False))
                self.assertRaises(ValueError,lumi.call,'lcc_dispatch',args|dict(controller_thread='other'))
                with patch.object(subprocess,'Popen',side_effect=OSError('simulated')):
                    self.assertRaises(OSError,lumi.call,'lcc_dispatch',args)
                self.assertEqual(lumi.call('lcc_status',dict(job=rid))['result'],'launch_failed')
                self.assertNotIn(rid,lumi.plans)
                self.assertEqual(guard.status()['runs'][rid]['waiting'],0)
                self.assertEqual(os.environ['CODEX_THREAD_ID'],'test-owner')

    def test_agy_save_failure(self):
        guard.grant('test',[('AGY','agy',AGY)])
        permit=guard.Permit('AGY','agy',AGY)
        @contextlib.contextmanager
        def fake(permit,*args,**kwargs):
            permit.claim()
            class Child:
                pid=42
                returncode=0
                def communicate(self):return b'{"status":"SUCCESS","response":"demo"}',b''
            yield Child()
        def save(dest,state):
            if state['state']=='completed':raise OSError('disk full')
        out=self.root/'agy'
        with patch.object(agy_run,'managed',fake),patch.object(agy_run,'save',save),patch.object(agy_run,'snapshot',return_value=set()):
            self.assertRaises(OSError,agy_run.run,None,out,'test','test-low','single','low',30,'answer',permit)
        self.assertEqual(guard.status()['runs']['test']['active'],0)
        self.assertEqual((out/'answer.md').read_text(),'demo')

    def test_dispatch_roundtrip(self):
        f=self.root/'source.txt'
        f.write_text('first')
        job=DSH|dict(write=True,files=[str(f)])
        self.approve(job)
        plan=list(dispatch.prepare(job,self.root,INFO))
        # Real supervised child, simulated provider protocol, no external CLI.
        program="""
import json, sys, os
from pathlib import Path
assert not os.environ.get('CODEX_THREAD_ID') and not os.environ.get('UNRELATED_CREDENTIAL')
assert sys.stdin.read()=='test'
assert Path('source.txt').read_text()=='first'
Path('result.md').write_text('delivered')
print(json.dumps(dict(type='session',sessionId='local')))
print(json.dumps(dict(type='final',reason=dict(kind='completed'),text='demo')))
"""
        plan[1]=[sys.executable,'-B','-c',program]
        plan[-1].announce=lambda:dispatch.begin(plan[0],plan[3],'DSH',role='role',title='demo')
        rows=[dict(seq=1,type='assistant/message',data=dict(usage=dict(inputTokens=1,outputTokens=1),
              message=dict(source=dict(model='model',provider='demo')))),dict(seq=2,type='turn/end',data=dict(reason=dict(kind='completed')))]
        with patch.object(usage,'rows',return_value=iter(rows)),patch.dict(os.environ,UNRELATED_CREDENTIAL='example'):
            result=dispatch.run(plan)
        self.assertEqual(result['state'],'completed')
        self.assertEqual(guard.status()['runs']['test']['active'],0)
        self.assertTrue(lumi.call('lcc_review',dict(job='test',decision='采纳',text='demo'))['recorded'])
        with ledger.db() as c:
            docs=dict(c.execute('select kind,body from docs'))
            self.assertEqual(docs,{'answer.md':'demo','workspace/result.md':'delivered'})

    def test_failed_worker_and_replay(self):
        with patch.dict(os.environ,{'CODEX_THREAD_ID':'test-owner'}):
            rid=self.stage('AGY',AGY)
            args=dict(plan=rid,confirmed=True)
            class Worker:
                stdin=io.BytesIO()
            with patch.object(subprocess,'Popen',return_value=Worker()):
                self.assertEqual(lumi.call('lcc_dispatch',args)['job'],rid)
            self.assertRaises(KeyError,lumi.call,'lcc_dispatch',args)
            path=lumi.base/rid
            fake=io.TextIOWrapper(io.BytesIO(('agy.py\n'+json.dumps(AGY)).encode()))
            with patch.object(sys,'stdin',fake),patch.object(subprocess,'Popen',side_effect=OSError('local failure')):
                lumi.worker(path)
            self.assertFalse((path/'plan.tmp').exists())
            self.assertEqual((path/'result').read_text(),'worker_failed')
            self.assertEqual(guard.status()['runs'][rid]['waiting'],0)

    def test_swarm_ledger(self):
        ledger.add('test','alpha','demo','role','demo/model','low','swarm','DSH')
        ledger.event('test','alpha',state='completed',members=2,usage_complete=True)
        for mid in ('a','b'):
            self.assertRaises(ValueError,ledger.event,'test','Lumi',decision='采纳',note='demo')
            ledger.add('test',mid,'demo','role','demo/model','low','swarm','DSH',parent='alpha')
            ledger.event('test',mid,state='completed')
        ledger.event('test','Lumi',decision='采纳',note='demo')

    def test_ui_and_protocol(self):
        for text in [native.page().split('<script>')[1].split('</script>')[0],(SKILL/'dashboard/ui.js').read_text('utf8'),
                     (PLUGIN/'choose.html').read_text('utf8').split('<script>')[1].split('</script>')[0]]:
            subprocess.run(['node','--check'],input=text.encode(),check=True)
        req=[dict(method='initialize',params=dict(protocolVersion='2025-06-18')),dict(method='tools/list'),dict(method='resources/list')]
        raw='\n'.join(json.dumps(x|dict(jsonrpc='2.0',id=n)) for n,x in enumerate(req))+'\n'
        p=subprocess.run([sys.executable,'-B',PLUGIN/'lumi.py'],input=raw.encode(),capture_output=True,check=True)
        init,tools,resources=[json.loads(line)['result'] for line in p.stdout.splitlines()]
        self.assertEqual(init['serverInfo']['version'],'4.1.0-rc.1')
        self.assertIn('lcc_dispatch',[t['name'] for t in tools['tools']])
        self.assertTrue(any('v401' in x['uri'] for x in resources['resources']))

if __name__=='__main__':unittest.main(verbosity=2)
