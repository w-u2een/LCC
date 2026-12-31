import json, os, sqlite3, subprocess, sys, tempfile, unittest
from pathlib import Path

root = Path(__file__).resolve().parents[2]
plugin = root/'market/plugins/lumi-command-center/lumi.py'
cli = root/'agent-orchestrator/dashboard/control.py'

class DirectTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.env = dict(os.environ, LUMI_HOME=tmp.name, LUMI_RUN='a'*24, PYTHONUTF8='1')

    def invoke(self, file, *args, data=''):
        return subprocess.run([sys.executable,'-B',file,*args],env=self.env,
            input=data,encoding='utf8',capture_output=True,timeout=15)

    def rpc(self, name, **args):
        req = dict(jsonrpc='2.0',id=1,method='tools/call',params=dict(name=name,arguments=args))
        p = self.invoke(plugin,data=json.dumps(req)+'\n')
        self.assertEqual(p.returncode,0,p.stderr)
        return json.loads(p.stdout)['result']

    def test_route(self):
        for field,value in [('kind','engineering'),('strategy','secret-value'),('risk',5),
                            ('size',None),('coupled',1),('available','secret-value')]:
            result = self.rpc('lcc_route',**({'kind':'implement'}|{field:value}))
            self.assertTrue(result['isError'])
            msg = result['content'][0]['text']
            self.assertIn(field,msg)
            self.assertNotIn(str(value),msg)
        result = self.rpc('lcc_route',kind='implement',coupled=True,size='small')
        self.assertEqual(json.loads(result['content'][0]['text'])['mode'],'direct')

    def test_direct(self):
        result = self.rpc('lcc_direct',title='local',text='token=example')
        job = json.loads(result['content'][0]['text'])['job']
        self.assertNotEqual(job,self.env['LUMI_RUN'])
        bad = self.invoke(cli,'note','--text','example')
        self.assertIn('direct',bad.stderr)
        self.assertNotEqual(bad.returncode,0)
        self.assertNotIn('Traceback',bad.stderr)
        self.env['LUMI_RUN'] = job
        self.assertEqual(self.invoke(cli,'note','--text','follow up').returncode,0)
        self.assertTrue(self.rpc('lcc_review',job=job,decision='采纳',text='test')['isError'])
        p = self.invoke(cli,'direct','--title','local','--text','done')
        self.assertRegex(p.stdout.strip(),r'^[0-9a-f]{24}$')
        (self.home/'settings.json').write_text('{"privacy":true}')
        self.assertTrue(self.rpc('lcc_direct',title='private',text='hidden')['isError'])
        db = sqlite3.connect(self.home/'history.db')
        self.addCleanup(db.close)
        self.assertEqual(db.execute('select count(*) from jobs').fetchone()[0],2)
        rows = db.execute('select info from events').fetchall()
        self.assertEqual(len(rows),3)
        self.assertNotIn('example',str(rows))
