from ledger import *
sys.path.insert(0,str(BASE.parent/'scripts'))
import guard
from contextlib import closing
import meter,webbrowser,http.server,urllib.parse,hashlib
from concurrent.futures import ThreadPoolExecutor
token=secrets.token_urlsafe(32)
tickets={}
grants={}
last=time.time()
refresh=threading.Event()
shutdown=threading.Event()
def collect(kind):
    try:
        if kind=='Spacetime':
            b=meter.balance()
            fields='date model requests actual_cost cost total_tokens'.split()
            def pick(v):return {k:v[k] for k in fields if k in v}
            d=dict(balance=b.get('balance'),unit=b.get('unit'),today=pick(b['usage']['today']),total=pick(b['usage']['total']),daily=[pick(i) for i in b['daily_usage']],models=[pick(i) for i in b['model_stats']])
        else:
            d=meter.quota()
            if not d:raise ValueError()
    except Exception as e:d={'error':type(e).__name__}
    with db() as c:c.execute('insert into meters values(?,?,?)',(time.time(),kind,dumps(d)))
manual_refresh=threading.Event()

def meter_cycle(prev,cfg,manual=False):
    if not cfg['meters']:return prev
    now=time.time()
    if not manual and now-prev<=12:return prev
    with read_db() as c:
        newer=c.execute("select 1 from events where t>? and t<? and json_extract(info,'$.state') in ('completed','failed','timeout','recovered_draft','blocked','team_unverified','route_mismatch','evidence_missing','record_failed') limit 1",(prev,now-6)).fetchone()
        if not (manual or newer or (now-prev>=max(60,cfg['refresh']) and (now-last<100 or active()))):return prev
        use_dsh=manual or c.execute("select 1 from members where json_extract(meta,'$.platform')='DSH' and job in (select job from events where t>?) limit 1",(now-300,)).fetchone()
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(collect,['Spacetime','AGY'] if use_dsh else ['AGY']))
    return now

def poll():
    prev=0
    while not shutdown.is_set():
        refresh.wait(3)
        refresh.clear()
        manual=manual_refresh.is_set()
        if manual:manual_refresh.clear()
        try:prev=meter_cycle(prev,config(),manual)
        except (OSError,sqlite3.Error):continue

def active():
    with read_db() as c:
        return c.execute("""select 1 from events where rowid in (select max(rowid) from events where t>? and json_extract(info,'$.state') is not null group by job,mid) and json_extract(info,'$.state') in ('prepared','running') limit 1""",(time.time()-7400,)).fetchone()
class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def respond(self,s,mime='application/json',code=200,preview=False):
        b=s.encode()
        self.send_response(code)
        for k,v in {'Content-Type':mime+'; charset=utf-8','Cache-Control':'no-store','Referrer-Policy':'no-referrer','Content-Length':str(len(b)),'X-Content-Type-Options':'nosniff','Content-Security-Policy':"sandbox allow-scripts; default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'; frame-ancestors 'self'" if preview else "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"}.items():self.send_header(k,v)
        self.end_headers()
        try:self.wfile.write(b)
        except ConnectionError:pass
    def ok(self):
        return self.headers.get('Host')==addr and self.headers.get('Origin',origin)==origin and secrets.compare_digest(self.headers.get('Authorization',''),'Bearer '+token)
    def do_GET(self):
        global last
        if self.headers.get('Host')!=addr:return self.respond('{}',code=403)
        if self.path.startswith('/preview/') and self.headers.get('Sec-Fetch-Dest')=='iframe':
            deadline,code=tickets.pop(self.path,(0,''))
            if time.time()<deadline:return self.respond(code,'text/html',preview=True)
        if self.path in ['/','/ui.js' ,'/style.css']:
            f,m={'/':('index.html','text/html'),'/ui.js':('ui.js','text/javascript'),'/style.css':('style.css','text/css')}[self.path]
            return self.respond((BASE/f).read_text('utf8'),m)
        if not self.ok():return self.respond('{}',code=403)
        last=time.time()
        if self.path=='/events':
            self.send_response(200)
            self.send_header('Content-Type','text/event-stream')
            self.send_header('Cache-Control','no-store')
            self.end_headers()
            try:
                with closing(sqlite3.connect(ROOT/'history.db')) as watch:
                    prior=None
                    for i in range(180):
                        version=watch.execute('pragma data_version').fetchone()[0]
                        if prior!=version or i%20==0:
                            last=time.time()
                            self.wfile.write(b'data: update\n\n' if prior!=version else b': ping\n\n')
                            self.wfile.flush()
                            prior=version
                        if shutdown.wait(.5):break
            except OSError:pass
            return
        if self.path=='/state':
            view=history()
            view['version']='4.1.0-rc.1'
            try:view['guard']=guard.status()
            except Exception:view['guard']={'action':'unknown','runs':{}}
            return self.respond(dumps(view))
        if self.path.startswith('/docs?'):
            q=urllib.parse.parse_qs(self.path[6:])
            with read_db() as c:
                body=dict(c.execute('select kind,body from docs where job=? and mid=?',(q.get('job',[''])[0],q.get('mid',[''])[0])))
            return self.respond(dumps(body))
        self.respond('{}',code=404)
    def do_POST(self):
        if self.path=='/redeem' and self.headers.get('Origin')==origin and self.headers.get('Host')==addr:
            code=self.headers.get('X-Lumi-Pass','')
            if grants.pop(code,0)>time.time():return self.respond(dumps({'token':token}))
            return self.respond('{}',code=403)
        if not self.ok() or self.headers.get('Origin')!=origin:return self.respond('{}',code=403)
        try:
            n=int(self.headers.get('Content-Length',0))
            if not 0<n<=12000:raise ValueError()
            p=json.loads(self.rfile.read(n))
            if self.path=='/guard':
                if p.get('action') not in ('pause','stop'):raise ValueError()
                return self.respond(dumps(guard.control(p['action'])))
            if self.path=='/panel':
                for k,v in list(grants.items()):
                    if v<time.time():grants.pop(k,None)
                code=secrets.token_urlsafe(24)
                grants[code]=time.time()+90
                return self.respond(dumps({'url':origin+'/#panel-'+code}))
            if self.path=='/ticket':
                with read_db() as c:
                    row=c.execute('select body from docs where job=? and mid=? and kind=?',(p['job'],p['mid'],p['kind'])).fetchone()
                if not row or not p['kind'].endswith('.html'):raise ValueError()
                for k,v in list(tickets.items()):
                    if time.time()>v[0]:tickets.pop(k,None)
                key='/preview/'+secrets.token_urlsafe(24)
                tickets[key]=(time.time()+25,row[0])
                return self.respond(dumps({'path':key}))
            if self.path=='/settings':
                cfg=config()
                if p['launch'] not in ('always','smart','manual','silent'):raise ValueError()
                names=list(dict.fromkeys(p['names'].split()))
                if not 1<=len(names)<=256 or not all(re.fullmatch(r'[\w-]{1,24}',i) and i.lower()!='lumi' for i in names):raise ValueError()
                cfg.update(names=names,privacy=bool(p['privacy']),meters=bool(p['meters']),launch=p['launch'],refresh=max(60,min(3600,int(p['refresh']))))
                tmp=ROOT/('prefs-'+secrets.token_hex(6))
                tmp.write_text(dumps(cfg),'utf8')
                tmp.replace(ROOT/'settings.json')
            elif self.path=='/refresh':
                if not config()['meters']:return self.respond(dumps(dict(ok=False,disabled=True)))
                manual_refresh.set()
                refresh.set()
            elif self.path=='/delete':
                with db() as c:
                    for table in ('members','events','docs'):c.execute('delete from '+table+' where job=?',(p['job'],))
                    c.execute('delete from jobs where id=?',(p['job'],))
            elif self.path=='/note':
                if p['decision'] not in ['采纳','修正','保留争议','待复核','评分','主控记录','实扣']:raise ValueError()
                if config()['privacy']:raise ValueError()
                event(p['job'],p['mid'],decision=p['decision'],note=safe(p['text'][:1500]))
            else:raise ValueError()
            self.respond('{"ok":true}')
        except Exception:self.respond('{}',code=400)
def start():
    global addr,origin
    import msvcrt
    ROOT.mkdir(parents=True,exist_ok=True)
    lock=open(ROOT/'service2.lock','a+b')
    show='show' in sys.argv
    try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
    except OSError:
        (ROOT/'wake').touch()
        if show:
            for i in range(30):
                if (ROOT/'local2.url.txt').exists():break
                time.sleep(.1)
            url=(ROOT/'local2.url.txt').read_text()
            if re.fullmatch(r'http://127\.0\.0\.1:\d+/#[-\w]+',url):webbrowser.open(url)
        return
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler)
    addr='127.0.0.1:'+str(server.server_port)
    origin='http://'+addr
    link=origin+'/#'+token
    (ROOT/'local2.url.txt').write_text(link)
    if show:webbrowser.open(link)
    threading.Thread(target=poll,daemon=True).start()
    server.timeout=2
    while True:
        server.handle_request()
        if (ROOT/'wake').exists():
            (ROOT/'wake').unlink(missing_ok=True)
            refresh.set()
        if time.time()-last>1800 and not active():break
    shutdown.set()
    server.server_close()
    (ROOT/'local2.url.txt').unlink(missing_ok=True)
if __name__=='__main__':start()
