"""Optional local instrumentation; never block a model because the dashboard is offline."""
import os,sys
from pathlib import Path
try:
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'dashboard'))
    from ledger import key,hook
    def begin(dest,state,platform,**kw):
        os.environ.setdefault('LUMI_RUN',key(dest.parent))
        hook('begin',dest,state,platform=platform,**kw)
except Exception:
    def begin(*a,**kw):pass
    def hook(*a,**kw):pass
