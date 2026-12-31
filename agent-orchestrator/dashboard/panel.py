import urllib.request,re
from ledger import *
def panel():
    launch(False)
    for i in range(60):
        time.sleep(.15)
        try:
            url=(ROOT/'local2.url.txt').read_text()
            if not re.fullmatch(r'http://127\.0\.0\.1:\d+/#[-\w]+',url):continue
            base,token=url.split('/#')
            class NoRedirect(urllib.request.HTTPRedirectHandler):
                def redirect_request(self,*args):return None
            request=urllib.request.Request(base+'/panel',b'{}',headers={'Origin':base,'Authorization':'Bearer '+token})
            with urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect()).open(request,timeout=2) as response:
                return json.load(response)['url']
        except OSError:pass
    raise RuntimeError('Dashboard unavailable')
if __name__=='__main__':print(panel())

