"""Bind DSH approval to the exact inputs passed to the CLI. No file bodies in guard.db."""
import hashlib
import json
import os
from pathlib import Path


def fingerprint(path):
    if path.is_symlink() or path.is_junction() or not path.is_file():
        raise ValueError('invalid input file')
    with path.open('rb') as stream:
        length = os.fstat(stream.fileno()).st_size
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    return length, digest


def workspace_files(root):
    result = []
    def visit(folder):
        for f in sorted(folder.iterdir(), key=lambda p: p.name):
            if f.is_symlink() or f.is_junction():
                raise ValueError('linked workspace entry')
            name = str(f.relative_to(root))
            if f.is_dir():
                result.append((name, 'directory'))
                visit(f)
            else:
                result.append((name, fingerprint(f)))
    visit(root)
    return result


def resume_info(job):
    from usage import rows, SID
    old = Path(job['resume']).resolve(strict=True)
    raw = (old / 'status.json').read_bytes()
    prev = json.loads(raw.decode('utf-8-sig'))
    same = (prev['mode'] == job.get('mode', 'single') and prev['model'] == job['model']
            and prev.get('effort') == job.get('effort') and prev['write'] == job.get('write', False))
    sid = prev['session']
    if not same or prev['state'] not in ('completed', 'failed', 'timeout') or not SID.fullmatch(sid):
        raise ValueError('invalid prior session')
    cwd = Path(prev['cwd']).resolve(strict=True)
    history = iter(rows(sid))
    header = next(history)
    if Path(header['cwd']).resolve() != cwd or header['id'] != sid:
        raise ValueError('session workspace mismatch')
    cursor = 0
    log = hashlib.sha256()
    for item in history:
        log.update(json.dumps(item, sort_keys=True, allow_nan=False).encode() + b'\n')
        cursor = max(cursor, item.get('seq', 0))
    return dict(directory=str(old), status=hashlib.sha256(raw).hexdigest(), sid=sid,
                cwd=str(cwd), cursor=cursor, history=log.hexdigest(), files=workspace_files(cwd))


def binding(job, workspace=None):
    if job.get('resume') is not None:
        return resume_info(job)
    inputs = []
    names = set()
    for src in job.get('files', []):
        path = Path(src)
        name = path.name
        if name.casefold() in names:
            raise ValueError('duplicate input')
        names.add(name.casefold())
        inputs.append((str(path.resolve(strict=True)), name, fingerprint(path)))
    if workspace is not None:
        if workspace.is_symlink() or workspace.is_junction() or not workspace.is_dir():
            raise ValueError('invalid workspace')
        expected = sorted((name, fp) for _, name, fp in inputs)
        if expected != workspace_files(workspace):
            raise ValueError('workspace changed')
    return inputs
