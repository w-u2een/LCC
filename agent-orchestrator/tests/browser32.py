"""Isolated Playwright/HTTP smoke tests. No provider, metering, or real dashboard."""
import json, os, sys, tempfile, threading, http.server, urllib.request, urllib.error
from pathlib import Path
from playwright.sync_api import sync_playwright

skill=Path(__file__).resolve().parents[1]
plugin=skill.parent/'market/plugins/lumi-command-center'
sys.path[:0]=[str(skill/'scripts'),str(skill/'dashboard'),str(plugin)]
with tempfile.TemporaryDirectory() as t:
    os.environ.update(LUMI_HOME=t,LUMI_RUN='test',LUMI_TITLE='offline')
    import ledger, server, guard, native
    guard.ROOT=Path(t)
    assert ledger.ROOT==server.ROOT==native.ROOT==guard.ROOT
    def settings(private):
        (Path(t)/'settings.json').write_text(json.dumps(dict(launch='silent',meters=False,privacy=private)))
    def member(job,state):
        ledger.add(job,'alpha','模拟验证','review','demo/model','low','single','DSH')
        ledger.event(job,'alpha',state=state,usage={},protection='bounded',host={'total_tokens':123},changed=2)
    settings(True)
    member('private','completed')
    settings(False)
    member('test','unreported')
    httpd=http.server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler)
    httpd.daemon_threads=False
    server.addr='127.0.0.1:'+str(httpd.server_port)
    server.origin='http://'+server.addr
    link=server.origin+'/#'+server.token
    (Path(t)/'local2.url.txt').write_text(link)
    thread=threading.Thread(target=httpd.serve_forever,daemon=True)
    thread.start()

    def post(job,decision,auth=True):
        hdr={'Origin':server.origin}
        if auth:hdr['Authorization']='Bearer '+server.token
        req=urllib.request.Request(server.origin+'/note',json.dumps(dict(job=job,mid='Lumi',decision=decision,text='demo')).encode(),headers=hdr)
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req,timeout=4) as res:return res.status
        except urllib.error.HTTPError as err:return err.code

    try:
        assert post('test','待复核',False)==403
        assert post('private','待复核')==400
        assert post('test','采纳')==400
        assert post('test','待复核')==200
        assert native.invoke('lcc_view',dict(route='/state'))['_meta']['lumiData']['version']=='4.1.0-rc.1'
        print('PASS HTTP authorization, private notes, review eligibility, native bridge')
        with sync_playwright() as pw:
            browser=pw.chromium.launch(channel='chrome',headless=True,args=['--disable-background-networking'])
            errors=[]
            page=browser.new_page(viewport=dict(width=1280,height=810))
            page.on('pageerror',lambda exc:errors.append(str(exc)))
            page.set_default_timeout(15000)
            requests=[]
            page.on('request',lambda req:requests.append(req.url) if req.url.endswith('/state') else None)
            page.goto(link,wait_until='domcontentloaded')
            page.get_by_text('已连接',exact=True).wait_for()
            page.get_by_text('执行与交付',exact=True).wait_for()
            page.wait_for_timeout(1300)
            prior=len(requests)
            page.wait_for_timeout(4700)
            assert prior==len(requests),('redundant state requests',prior,len(requests))
            print('PASS SSE connected, no redundant state fetches')
            assert '已写回 2 个文件' in page.locator('body').inner_text()
            assert page.evaluate('tokens({})===null && tokens({total_tokens:0})===0 && tokens({input:1,output:3})===4')
            assert page.evaluate("teamTokens([{usage:{input:2,output:1}},{usage:{}}])==='未知'")
            assert page.evaluate("verdict([...job.events,{id:'Lumi',decision:'采纳'}])==='待复核'")
            page.get_by_role('button',name='添加记录').click()
            page.locator('#decision').select_option(label='采纳')
            page.locator('#modal textarea').fill('demo')
            page.locator('[data-a=submit]').click()
            page.get_by_text('结果未齐或待核验，暂不能采纳').wait_for()
            page.locator('[data-a=close]').click()
            ledger.event('test','alpha',state='completed',usage=dict(input=2,output=1))
            page.get_by_text('执行完成',exact=True).wait_for()
            assert post('test','采纳')==200
            page.locator('.review').get_by_text('Lumi · 已验收',exact=True).wait_for()
            for width in [1280,380]:
                page.set_viewport_size(dict(width=width,height=810))
                page.wait_for_timeout(300)
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
                assert page.locator('[data-v=stop]').is_visible()
            page.locator('[data-v=pause]').click()
            page.get_by_text('已暂停派发',exact=True).wait_for()
            page.locator('[data-v=stop]').click()
            page.locator('[data-a=halt]').click()
            page.get_by_text('已全局急停',exact=True).wait_for()
            assert guard.stopped()
            page.close()
            print('PASS Chromium wide and narrow, unknown usage, failed and successful review, pause and stop')
            app=browser.new_page(viewport=dict(width=400,height=800))
            app.on('pageerror',lambda exc:errors.append(str(exc)))
            app.set_default_timeout(6000)
            app.set_content('<iframe style="width:380px;height:750px"></iframe>')
            snapshot=native.invoke('lcc_view',dict(route='/state'))['_meta']['lumiData']
            app.evaluate("""({html,snapshot})=>{
                addEventListener('message',e=>{
                    const {id,method}=e.data
                    if(!id)return
                    const result=method==='ui/initialize'?{hostContext:{theme:'dark'}}:{_meta:{lumiData:snapshot}}
                    e.source.postMessage({jsonrpc:'2.0',id,result},'*')
                })
                document.querySelector('iframe').srcdoc=html
            }""",dict(html=native.page(),snapshot=snapshot))
            frame=app.frame_locator('iframe')
            frame.get_by_text('已连接',exact=True).wait_for()
            frame.get_by_text('已全局急停',exact=True).wait_for()
            assert not errors,errors
            print('PASS native resource rendering with simulated host, no page exceptions')
            browser.close()
    finally:
        server.shutdown.set()
        httpd.shutdown()
        httpd.server_close()
        thread.join(3)
