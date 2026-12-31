"""Single-file AGY delivery and bounded, read-only transcript diagnostics."""
import json
import re
from pathlib import Path

BRAIN = Path.home()/'.gemini/antigravity-cli/brain'
UUID = re.compile(r'[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}', re.I)
KINDS = {'html': ('index.html','HTML'), 'svg': ('image.svg','SVG'),
         'markdown': ('answer.md','Markdown'), 'text': ('answer.txt','plain text')}

def schema(kind):
    label = KINDS[kind][1]
    description = ('Return the complete standalone '+label+' source directly here. '
                   'No tools or filesystem operations. No surrounding code fences.')
    return dict(type='object',properties={kind:dict(type='string',description=description)},required=[kind])

def complete(kind, value):
    if not isinstance(value,str) or not value.strip(): return False
    if kind in ('html','svg'):
        return bool(re.search('<'+kind+r'\b',value,re.I) and
                    re.search('</'+kind+r'\s*>\s*$',value,re.I) and
                    not value.lstrip().startswith('```'))
    return True

def extract(kind, result):
    response = result.get('response')
    if kind == 'answer':
        return response if isinstance(response,str) and response.strip() else None
    obj = result.get('structured_output')
    if not isinstance(obj,dict) and isinstance(response,str):
        try: obj = json.loads(response)
        except ValueError: obj = {kind:response}
    value = obj.get(kind) if isinstance(obj,dict) else None
    return value if complete(kind,value) else None

def classify(text):
    text = str(text).lower()
    patterns = {
        'stream_interrupted':r'unexpected eof|stream reading error|connection reset',
        'permission_denied':r'permission check failed|permission denied|soft-denying|user denied',
        'timeout':r'timeout|timed out|deadline exceeded',
        'quota_or_rate_limit':r'\b429\b|resource.exhausted|quota exceeded',
        'auth':r'\b401\b|unauthenticated|not logged in|login required',
        'network':r'request failed|connection refused|no such host|tls handshake'}
    return {name for name,pat in patterns.items() if re.search(pat,text)}

def snapshot():
    if not BRAIN.is_dir(): return set()
    return {p.name for p in BRAIN.iterdir() if UUID.fullmatch(p.name)}

def position(cid):
    if not UUID.fullmatch(cid):return None
    f=BRAIN/cid/'.system_generated/logs/transcript_full.jsonl'
    try:
        if f.resolve().is_relative_to(BRAIN.resolve()):return f.stat().st_size
    except OSError:pass

def transcript(before, cid, task, model, cwd, kind, offset=None):
    """Only match fresh transcripts from this invocation; never run proposed actions."""
    if cid and not UUID.fullmatch(cid): return {'unmatched_session'},None
    candidates = snapshot()-before
    if cid: candidates={cid} if offset is not None else candidates & {cid}
    hits=[]
    for key in candidates:
        try:
            file = BRAIN/key/'.system_generated/logs/transcript_full.jsonl'
            if not file.resolve().is_relative_to(BRAIN.resolve()) or file.stat().st_size>32000000: continue
            with file.open(encoding='utf-8-sig') as stream:
                if offset is not None:stream.seek(offset)
                first=json.loads(next(line for line in stream if line.strip()))
                if first.get('type')!='USER_INPUT' or not first.get('content','').startswith(
                        '<USER_REQUEST>\n'+task+'\n</USER_REQUEST>'): continue
                events=[json.loads(line) for line in stream if line.strip()]
            if any(e.get('type')=='USER_INPUT' for e in events): continue
            if {e['model'] for e in events if e.get('model')}!={model}: continue
            tags=set()
            drafts=[]
            for event in events:
                tags.update(classify(event.get('error','')))
                for call in event.get('tool_calls') or []:
                    name=call.get('name')
                    args=call.get('args') or {}
                    if name=='write_file' and kind in KINDS:
                        path=Path(args.get('Path',''))
                        if path.is_absolute() and path.resolve().parent==cwd.resolve():
                            value=args.get('Content')
                            if complete(kind,value): drafts.append(value)
                    if name=='finish' and kind in KINDS and cid==key:
                        if complete(kind,args.get(kind)): drafts.append(args[kind])
            hits.append((tags,drafts))
        except (ValueError,TypeError,OSError,StopIteration,AttributeError): continue
    if len(hits)!=1: return {'ambiguous_session' if hits else 'unmatched_session'},None
    tags,drafts=hits[0]
    if len(drafts)>1: tags.add('multiple_drafts')
    return tags,drafts[0] if len(drafts)==1 else None
