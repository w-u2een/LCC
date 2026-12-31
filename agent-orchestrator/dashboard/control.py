from ledger import *
import argparse
p=argparse.ArgumentParser()
p.add_argument('action',choices=['reserve','settle','policy','open','serve','note','direct','import','jobs'])
p.add_argument('--roster',type=Path)
p.add_argument('--exited',action='store_true')
p.add_argument('--multi',action='store_true')
p.add_argument('--run',type=Path)
p.add_argument('--title')
p.add_argument('--text')
p.add_argument('--member',default='Lumi')
p.add_argument('--decision',default='主控记录')
def ingest(folder,title,roles=None):
    for path in folder.glob('*/status.json'):
        state=json.loads(path.read_text('utf-8-sig'))
        mid=path.parent.name
        job=key(folder)
        end=path.stat().st_mtime
        start=state.get('started',end-state.get('seconds',0))
        add(job,mid,title,(roles or {}).get(mid,mid),state['model'],state.get('effort'),state['mode'],'DSH' if state.get('session') else 'AGY',start)
        with db() as c:
            if c.execute('select 1 from events where job=? and mid=?',(job,mid)).fetchone():continue
        if state.get('started'):event(job,mid,start,state='running',started=start)
        record(job,mid,state,start+state['seconds'] if 'seconds' in state else end)
        archive(job,mid,path.parent,state)
if __name__=='__main__':
    a=p.parse_args()
    if a.action=='reserve':reserve(os.environ['LUMI_RUN'],os.environ['LUMI_TITLE'],json.loads(a.roster.read_text('utf-8-sig')))
    elif a.action=='settle':
        if not a.exited:p.error('confirm all workers exited first')
        print(dumps(settle(os.environ['LUMI_RUN'])))
    elif a.action=='policy':print(dumps(display_policy(a.multi)))
    elif a.action=='open':launch(True)
    elif a.action=='serve':launch()
    elif a.action=='import':ingest(a.run.resolve(),a.title or a.run.name)
    elif a.action=='jobs':print([(j['id'],j['title']) for j in history()['jobs']])
    elif a.action=='direct':
        if a.run or a.member!='Lumi' or a.decision!='主控记录':p.error('direct 仅用于新建主控记录')
        try:print(direct_record(a.title,a.text))
        except PublicInputError as exc:p.error(str(exc))
    elif a.action=='note':
        if config()['privacy'] or not a.text:raise SystemExit('no note written')
        job=os.getenv('LUMI_RUN') or (key(a.run) if a.run else None)
        if not job:p.error('note 需要已有 LUMI_RUN 或 --run。单人新建记录请用 direct。')
        try:event(job,a.member,decision=a.decision,note=safe(a.text))
        except PublicInputError as exc:p.error(str(exc))
