"""Thread tab for LCC. Only local Python talks to the authenticated dashboard."""
import json,re,time,urllib.request,urllib.parse
from pathlib import Path
from ledger import ROOT,BASE,launch
resource=dict(uri='ui://lumi/command-center-v401.html',name='Lumi Command Center',mimeType='text/html;profile=mcp-app')
def register(tool):
    entry=tool('center','Open Lumi Command Center in this conversation. Does not dispatch models.')
    entry.update(title='Lumi Command Center',annotations={'readOnlyHint':True,'openWorldHint':False},
        _meta={'ui':{'resourceUri':resource['uri']},'openai/ui':{'entrypoints':[{'type':'thread'}]}})
    read=tool('view','Read the local panel snapshot or a selected member artifact.',{'route':{'type':'string'}},['route'])
    write=tool('action','Panel actions only. No execution or deletion.',{'route':{'type':'string','enum':['/note','/refresh','/guard','/settings','/web']},'body':{'type':'object'}},['route','body'])
    for t in [read,write]:
        t['_meta']={'ui':{'visibility':['app']}}
        t['annotations']={'readOnlyHint':t is read,'destructiveHint':False,'openWorldHint':False}
    return [entry,read,write]
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):return None
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
def local(route,body):
    for i in range(36):
        try:
            u=(ROOT/'local2.url.txt').read_text()
            if not re.fullmatch(r'http://127\.0\.0\.1:\d+/#[-\w]+',u):raise ValueError()
            origin,token=u.split('/#')
            req=urllib.request.Request(origin+route,None if body is None else json.dumps(body,ensure_ascii=False).encode(),headers={'Authorization':'Bearer '+token,'Origin':origin})
            with opener.open(req,timeout=4) as r:return json.load(r)
        except urllib.error.HTTPError:raise
        except OSError:
            if i==0:launch(False)
            time.sleep(.15)
    raise RuntimeError()
def invoke(name,args):
    if name=='lcc_center':
        return {'content':[{'type':'text','text':'Lumi · 协作中心'}]}
    route=args['route']
    if name=='lcc_view':
        if route.startswith('/docs?'):
            q=urllib.parse.parse_qs(route[6:],strict_parsing=True)
            route='/docs?'+urllib.parse.urlencode({k:q[k][0] for k in ('job','mid')})
        elif route!='/state':raise ValueError()
        data=local(route,None)
        if route=='/state' and data.get('version')!='4.1.0-rc.1':
            data['guard']={'action':'unknown','runs':{}}
    elif name=='lcc_action' and route in ('/note','/settings','/refresh','/guard','/web') and isinstance(args['body'],dict):
        if route=='/guard':
            import guard
            action=args['body']['action']
            if action not in ('pause','stop'):raise ValueError()
            data=guard.control(action)
        elif route=='/web':launch(True);data={'ok':True}
        else:data=local(route,args['body'])
    else:raise ValueError()
    return {'content':[],'_meta':{'lumiData':data}}
def page():
    html=(BASE/'index.html').read_text('utf8')
    css=(BASE/'style.css').read_text('utf8')
    js=(BASE/'ui.js').read_text('utf8')
    bridge=Path(__file__).with_name('bridge.js').read_text('utf8')
    html=html.replace('<link rel="stylesheet" href="/style.css">','<style>'+css+'</style>')
    return html.replace('<script src="/ui.js"></script>','<script>'+bridge+'\n'+js+'</script>')
