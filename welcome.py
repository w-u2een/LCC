"""Portable setup. No writes until explicit confirmation."""
import json, os, shutil, subprocess, sys, tempfile, tomllib, webbrowser
from pathlib import Path
from datetime import datetime
import tkinter as tk
from tkinter import messagebox

ROOT = Path(__file__).resolve().parent
HOME = Path(os.getenv("CODEX_HOME") or Path.home()/".codex")
DATA = Path(os.getenv("LUMI_HOME") or Path(os.environ["LOCALAPPDATA"])/"LumiCommandCenter")
if not HOME.is_absolute() or not DATA.is_absolute():
    raise ValueError("Absolute paths required")
CFG = HOME/"config.toml"
SKILL = HOME/"skills"/"agent-orchestrator"
SRC = ROOT/"agent-orchestrator"
PY = Path(sys.executable).with_name("python.exe")
MCP = ROOT/"market/plugins/lumi-command-center/lumi.py"
STATE = DATA/"portable-install.json"
ARGS = ["-E","-s","-X","utf8","-B",str(MCP)]
QUIET = subprocess.CREATE_NO_WINDOW

def probe():
    req = [{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"check","version":"1"}}},
           {"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}]
    result = subprocess.run([PY,*ARGS],input=b"".join((json.dumps(x)+"\n").encode() for x in req),
        capture_output=True,timeout=20,creationflags=QUIET)
    if result.returncode: raise ValueError(result.stderr.decode("utf8","replace")[-1200:])
    replies = {x["id"]:x["result"] for x in map(json.loads,result.stdout.splitlines())}
    if not {"lcc_route","lcc_dashboard","lcc_status"} <= {t["name"] for t in replies[2]["tools"]}:
        raise ValueError("MCP 工具不完整")

def write(path, data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as tmp:
        tmp.write(data)
    os.replace(tmp.name,path)

def config():
    return CFG.read_bytes() if CFG.exists() else b""

def install():
    if STATE.exists() or SKILL.exists() or SKILL.is_symlink() or SKILL.is_junction() or CFG.is_symlink():
        raise ValueError("发现已有安装、Skill 或链接。请先核对原配置，本程序不会覆盖。")
    old = config()
    if "lumi" in tomllib.loads(old.decode("utf-8-sig")).get("mcp_servers",{}):
        raise ValueError("已有 lumi 服务，请先核对配置。")
    probe()
    section = ('\n[mcp_servers.lumi]\ncommand = '+json.dumps(str(PY),ensure_ascii=False)+
               '\nargs = '+json.dumps(ARGS,ensure_ascii=False)+'\nstartup_timeout_sec = 60\n').encode()
    tomllib.loads((old+section).decode("utf-8-sig"))
    backup = DATA/"backups"/datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup.mkdir(parents=True)
    (backup/"config.toml").write_bytes(old)
    record = dict(backup=str(backup),existing=CFG.exists(),section=section.decode(),home=str(HOME),root=str(ROOT))
    SKILL.parent.mkdir(parents=True,exist_ok=True)
    import _winapi
    _winapi.CreateJunction(str(SRC),str(SKILL))
    try:
        if config()!=old: raise ValueError("配置已变化，请重试")
        write(STATE,json.dumps(record).encode())
        write(CFG,old+section)
    except Exception:
        STATE.unlink(missing_ok=True)
        SKILL.rmdir()
        raise

def remove():
    rec = json.loads(STATE.read_bytes())
    part = rec["section"].encode()
    current = config()
    if (rec["home"]!=str(HOME) or rec["root"]!=str(ROOT) or not SKILL.is_junction()
        or not SKILL.samefile(SRC) or current.count(part)!=1 or CFG.is_symlink()):
        raise ValueError("配置或目录已变化。为保护你的修改，已停止自动移除。")
    rest = current.replace(part,b"")
    tomllib.loads(rest.decode("utf-8-sig"))
    (Path(rec["backup"])/"pre-remove.toml").write_bytes(current)
    if rest or rec["existing"]: write(CFG,rest)
    else: CFG.unlink()
    SKILL.rmdir()
    STATE.unlink()

def app():
    w = tk.Tk()
    w.title("Lumi Command Center   /   4.1 Preview")
    w.configure(bg="#faf9fc")
    w.resizable(False,False)
    def label(text,size=11,color="#302e38"):
        tk.Label(w,text=text,font=("Microsoft YaHei UI",size),fg=color,bg="#faf9fc",justify="left",wraplength=480).pack(anchor="w",padx=32,pady=5)
    def act(fn):
        try:
            if fn=="demo":
                webbrowser.open((ROOT/"demo.html").as_uri())
            elif fn=="dashboard":
                subprocess.Popen([PY,"-E","-s","-B",SRC/"dashboard/server.py","show"],creationflags=QUIET)
            else:
                verb = "移除接入" if STATE.exists() else "备份配置、添加 lumi 服务和 Skill 目录联接"
                if not messagebox.askokcancel("确认更改",f"{verb}\n\n{CFG}\n{SKILL}\n\n备份保留在 {DATA/'backups'}\n操作前请关闭 Codex。"): return
                if STATE.exists(): remove()
                else: install()
                messagebox.showinfo("已完成","请重新打开 Codex，在新会话检查 lcc_status。")
                w.destroy()
        except Exception as e: messagebox.showerror("未完成",str(e))
    label("✦    L U M I     /     4.1",11,"#7052ab")
    label("欢迎使用 Lumi Command Center",19)
    label("先用一场模拟协作认识看板，或连接你自己的 Codex。")
    agy = Path(os.getenv("AGY_CLI") or Path(os.environ["LOCALAPPDATA"])/"agy/bin/agy.exe")
    try:
        probe()
        info="通过"
    except Exception as exc: info="失败 · "+str(exc)
    label("运行环境    Python "+sys.version.split()[0]+"\nCodex    "+("发现配置目录" if HOME.exists() else "未发现配置目录")+
          "\nSkill    "+("已发现" if SKILL.exists() else "未安装")+"\nMCP 自检    "+info+
          "\n服务配置    "+("发现 lumi 条目" if b"[mcp_servers.lumi]" in config() else "未发现标准条目")+
          "\nAGY    "+("已发现，登录状态未检查" if agy.is_file() else "未检测到 · 可选"))
    for name,key in [("体验模拟协作   →","demo"),("打开本地看板","dashboard"),("移除 Codex 接入" if STATE.exists() else "一键配置 Codex…","setup")]:
        tk.Button(w,text=name,command=lambda k=key:act(k),font=("Microsoft YaHei UI",11),bg="#7052ab" if key=="demo" else "#ede9f6",fg="white" if key=="demo" else "#352c46",relief="flat",pady=8).pack(fill="x",padx=32,pady=4)
    label("演示无需登录，不调用模型。",10,"#615970")
    w.mainloop()

if __name__=="__main__": app()
