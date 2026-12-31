import os, subprocess, tempfile, time
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path.cwd()
with sync_playwright() as agent, tempfile.TemporaryDirectory() as temp:
    browser = agent.chromium.launch(channel="msedge")
    page = browser.new_page(viewport={"width":1200,"height":760})
    page.goto((root/"demo.html").as_uri())
    page.click("#again")
    page.click("#next")
    assert page.locator(".live").count()==2
    page.screenshot(path="collaboration.png")
    for i in range(4): page.click("#next")
    page.click("#report")
    assert page.locator("article").is_visible()
    page.click("#again")
    assert not page.locator("article").is_visible()
    os.environ["LUMI_HOME"]=temp
    py=[str(root/"runtime/python.exe"),"-E","-s","-B"]
    dash=root/"agent-orchestrator/dashboard"
    subprocess.run(py+[dash/"control.py","direct","--title","LunaPractice · 导出复核（示例）","--text","已检查空列表、重复题目和跨章节样例。模拟记录，未调用模型。"],check=True,stdout=subprocess.DEVNULL)
    server=subprocess.Popen(py+[dash/"server.py"])
    try:
        link=Path(temp)/"local2.url.txt"
        for _ in range(100):
            if link.exists(): break
            time.sleep(.1)
        page.goto(link.read_text())
        page.wait_for_function("document.body.innerText.includes('LunaPractice')")
        page.screenshot(path="dashboard.png")
    finally:
        server.terminate()
        server.wait()
        browser.close()
