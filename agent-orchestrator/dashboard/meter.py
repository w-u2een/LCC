import json,os,subprocess,re
from pathlib import Path
from provider_env import provider_env
def balance():
    import yaml
    home=Path(os.environ.get('DSH_HOME',Path.home()/'.dsh'))
    key=os.environ.get('SPACETIME_API_KEY')
    if (home/'.credentials.yaml').is_file():
        key=yaml.safe_load((home/'.credentials.yaml').read_text('utf-8-sig')).get('refs',{}).get('SPACETIME_API_KEY',key)
    if not key: raise ValueError('missing ref')
    if not re.fullmatch('[A-Za-z0-9._~-]+',key):raise ValueError()
    r=subprocess.run([str(Path(os.environ['SystemRoot'])/'System32/curl.exe'),'-q','-fsS','--max-time','22','-H','@-','https://spacetimeai.cc/v1/usage'],input=('Authorization: Bearer '+key+'\n').encode(),capture_output=True,check=True,timeout=26,env=provider_env('meter'))
    return json.loads(r.stdout)
def quota():
    exe=Path(os.getenv('AGY_CLI',Path(os.environ['LOCALAPPDATA'])/'agy/bin/agy.exe'))
    if not exe.is_absolute() or exe.suffix.lower()!='.exe':raise ValueError()
    r=subprocess.run([exe,'usage','--json'],capture_output=True,timeout=35,env=provider_env('AGY'),check=True)
    return [l.split('\t')[:4] for l in json.loads(r.stdout)['response'].splitlines() if re.match('^(Gemini Models|Claude and GPT models)\t',l)]
