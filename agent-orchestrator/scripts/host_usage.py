"""Local session counters, never an invoice. Never store transcript text."""
import json,os,datetime
FIELDS=('input_tokens','cached_input_tokens','output_tokens','reasoning_output_tokens','total_tokens')

def sample(path):
    try:
        with open(path,'rb') as h:
            h.seek(max(0,os.fstat(h.fileno()).st_size-4194304))
            for line in reversed(h.read().splitlines()):
                if b'"total_token_usage"' not in line:continue
                e=json.loads(line)
                if e.get('type')!='event_msg' or e['payload'].get('type')!='token_count':continue
                v=e['payload']['info']['total_token_usage']
                if all(type(v.get(k)) is int for k in FIELDS):
                    return {k:v[k] for k in FIELDS}|dict(at=datetime.datetime.fromisoformat(e['timestamp']).timestamp())
    except Exception:pass

def delta(path,start,window=None):
    now=sample(path)
    if window is not None:
        window.update(start=(start or {}).get('at'),end=(now or {}).get('at'),fresh=bool(start and now and now['at']>start['at']))
    if start and now and now['at']>start['at'] and all(now[k]>=start[k] for k in FIELDS):
        return {k:now[k]-start[k] for k in FIELDS}

