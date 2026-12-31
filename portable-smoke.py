import os,tempfile,sys
from pathlib import Path
with tempfile.TemporaryDirectory() as temp:
    os.environ.update(CODEX_HOME=temp+"/codex",LUMI_HOME=temp+"/data")
    import welcome as w
    assert Path(sys.prefix).resolve()==w.ROOT/"runtime"
    win=w.tk.Tk()
    win.destroy()
    w.write(w.CFG,b'model = "test"\n')
    w.install()
    assert w.SKILL.samefile(w.SRC)
    w.remove()
    assert w.config()==b'model = "test"\n' and not w.SKILL.exists()
    sys.path[:0]=[str(w.SRC/"scripts"),str(w.SRC/"dashboard")]
    import guard,ledger,yaml
    assert guard.ROOT==ledger.ROOT==w.DATA
    ledger.direct_record("test","local")
    assert ledger.history()["jobs"][0]["title"]=="test"
    print("Portable runtime, MCP handshake, setup, rollback and ledger OK")
