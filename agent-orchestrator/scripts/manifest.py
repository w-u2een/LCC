"""Shared offline validation for CLI, approval, and MCP staging."""
import re

def require(value, message):
    if not value:
        raise ValueError(message)


def validate(platform, job, *, mcp=False, batch=False):
    require(isinstance(job, dict) and platform in ('AGY','DSH'), 'invalid manifest')
    agy = platform == 'AGY'
    allowed = {'prompt','model','effort','mode','timeout'}
    allowed |= {'format'} if agy else {'id','write','files','resume','members'}
    if agy and not mcp:allowed.update(('root','files','writes','delivery','resume','stream','role'))
    require(not set(job)-allowed, 'unknown job fields')
    keys = ['model','prompt']
    if agy or mcp:
        keys.append('mode')
    if agy or 'effort' in job:
        keys.append('effort')
    for k in keys:
        require(isinstance(job.get(k),str) and job[k].strip() and '\0' not in job[k], 'invalid '+k)
    limit = job.get('timeout',600 if agy else 1800)
    require(type(limit) is int and 10<=limit<=7200, 'invalid timeout')
    mode = job.get('mode','single')
    if agy:
        require(not batch and mode in ('single','review') and len(job['prompt'])<=8000, 'invalid AGY job')
        require(job['model'].endswith('-'+job['effort']), 'invalid effort')
        require(type(job.get('stream',False)) is bool,'invalid stream')
        require(job.get('role','staff') in ('research','explore','implement','process','test','review','staff','brain'),'invalid role')
        if 'resume' in job:require(isinstance(job['resume'],str) and bool(job['resume']),'invalid resume')
        if {'root','files','writes','delivery'} & job.keys():
            require({'root','files'}<=job.keys() and job.get('delivery','direct') in ('direct','copy'),'invalid scope')
            require(not job.get('writes') or (mode=='single' and job.get('format','answer')=='answer' and job.get('role') not in ('review','brain','research','explore')),'invalid write')
            from workspace import bind
            bind(job)
        kind = job.get('format','answer')
        require(kind=='answer' or (kind in ('html','svg','markdown','text') and mode=='single'), 'invalid format')
        return
    mid = job.get('id')
    require(isinstance(mid,str) and re.fullmatch('[a-zA-Z0-9_-]{1,48}',mid) and mid.lower()!='lumi', 'invalid member')
    require(re.fullmatch(r'[^/\s]+/\S+',job['model']), 'expected provider/model')
    require(mode in ('single','review','swarm') and not (batch and mode=='swarm'), 'invalid mode')
    write = job.get('write',False)
    require(type(write) is bool and not (mode=='review' and write), 'invalid write permission')
    if 'members' in job:
        n=job['members']
        require(mode=='swarm' and type(n) is int and 1<=n<=4, 'invalid team size')
    files = job.get('files',[])
    require(isinstance(files,list) and all(isinstance(x,str) and x.strip() for x in files), 'invalid files')
    if 'resume' in job:
        require(not batch and mode!='swarm' and 'files' not in job and isinstance(job['resume'],str)
                and job['resume'].strip(), 'invalid resume')
    if mcp:
        require(not (write or files or 'resume' in job), 'use standard adapter for file access')
