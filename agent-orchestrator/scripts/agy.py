"""Antigravity CLI adapter. Execute a validated, scoped job."""
import argparse,json,os,subprocess
from pathlib import Path
from agy_run import run
from guard import Permit
from manifest import validate
from provider_env import provider_env

def main():
    p=argparse.ArgumentParser()
    p.add_argument('manifest',type=Path)
    p.add_argument('--out',required=True,type=Path)
    p.add_argument('--execute',action='store_true')
    p.add_argument('--confirmed',action='store_true')
    a=p.parse_args()
    if a.execute and not a.confirmed: p.error('Wait for the user selection first')
    j=json.loads(a.manifest.read_text('utf-8-sig'))
    validate('AGY',j)
    model,effort,mode,task=j['model'],j['effort'],j['mode'],j['prompt']
    kind=j.get('format','answer')
    limit=j.get('timeout',600)
    exe=Path(os.getenv('AGY_CLI',Path(os.environ['LOCALAPPDATA'])/'agy/bin/agy.exe'))
    if not exe.is_absolute() or not exe.is_file() or exe.suffix.lower()!='.exe': p.error('invalid AGY_CLI')
    listing=subprocess.run([exe,'models'],capture_output=True,timeout=60,check=True,env=provider_env('AGY')).stdout.decode()
    if model not in [line.split()[0] for line in listing.splitlines() if line.strip()]: p.error('model unavailable')
    if not a.execute:
        print('Preview only',mode,model,effort,kind);return
    if j.get('role'):
        rules={'review':'Independently audit. Cite evidence, severity and limits.',
               'research':'Distinguish facts, sources, inference and uncertainty.',
               'explore':'Trace key files and interfaces. Cite paths and evidence.',
               'test':'Check edge cases and regressions. Distinguish measured and proposed tests.',
               'process':'Preserve sources and flag omissions. Count inputs and outputs.',
               'implement':'Implement within scope. Check acceptance criteria and report residual risks.',
               'brain':'Propose an independent design, alternatives and counterexamples.',
               'staff':'Complete the stated objective.'}
        task=rules[j['role']]+' Do not delegate or incur extra charges.\n'+task
    if mode=='review': task='Independent review only. Do not write files. Identify errors with evidence.\n'+task
    raise SystemExit(run(exe,a.out.resolve(),task,model,mode,effort,limit,kind,Permit('AGY',a.out.resolve().name,j)))
if __name__=='__main__': main()
