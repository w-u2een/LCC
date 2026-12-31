import os, re, json, shutil, subprocess, sys
from pathlib import Path
import yaml
from usage import HOME
from provider_env import provider_env

def cli():
    for p in (os.environ.get('DSH_CLI'),shutil.which('dsh.cmd'),r'D:\dsh\resources\runtime\cli\bin\dsh.cmd',shutil.which('dsh')):
        if p and Path(p).is_file(): return str(Path(p).resolve())
    raise ValueError('set DSH_CLI to trusted dsh.cmd')
def capture(args):
    p=subprocess.run([cli(),*args],capture_output=True,timeout=40,env=provider_env('DSH'))
    if p.returncode: raise ValueError('DSH CLI or profile load failed')
    return p.stdout.decode('utf-8-sig')
def inspect():
    version=capture(['--version']).strip()
    raw=capture(['--profile','headless','--dump-config'])
    routes={}
    def section(name):
        m=re.search(r'(?m)^- id: '+name+r'\s*$\n(?:[ \t]+[^\n]*\n|\n)*',raw)
        if not m: return {}
        try: return yaml.safe_load(m.group())[0]
        except yaml.YAMLError: raise ValueError('unknown profile format') from None
    default=section('agent-default-model').get('config',{})
    if default.get('model'): routes[default['provider']+'/'+default['model']]=[]
    providers=section('llm-pi-ai').get('config',{}).get('providers',{})
    for name,route in providers.items():
        for m in route.get('models',[]) or []:
            if isinstance(m,str): m={'id':m}
            routes[name+'/'+m['id']]=list(m.get('reasoningEfforts') or {})
    cred=section('credentials')
    return dict(cli=cli(),credential_check='provider lookup not attempted',version=version,default=default.get('model'),models=routes,
                local_store_enabled=bool(cred and not cred.get('disabled')),store_exists=(HOME/'.credentials.yaml').is_file(),
                team=all(section(k) and not section(k).get('disabled') for k in ['agent-team','tool-agent-team','subagent','tool-subagent']),
                usage_reader=(Path(sys.prefix)/'Library/bin/zstd.exe').is_file())
if __name__=='__main__':
    print(json.dumps(inspect(),indent=2))
