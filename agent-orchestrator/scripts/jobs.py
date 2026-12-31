"""Bounded collection. No execution, permission renewal or automatic retries."""
import argparse, json, re, time
from pathlib import Path

KEYS = 'state model effort phase last_tool changed delivery round diagnostics artifact wall_seconds usage host sample_window source_changed stream_warnings protection exit'.split()
ARTIFACTS = ('answer.md', 'draft.txt', 'changes.json', 'rollback.json', 'originals')
NON_TERMINAL = frozenset({'pending', 'prepared', 'running'})
SUCCESS_STATES = frozenset({'finished', 'done', 'completed', 'ok', 'succeeded'})
CONTINUE_STATES = frozenset({'completed','timeout','recovered_draft','failed'})
_JOB_ID_RE = re.compile(r'[a-f0-9]{24}')
_RACE_ATTEMPTS = 3
_RACE_DELAY = 0.02


def _read_text(path, attempts=_RACE_ATTEMPTS, delay=_RACE_DELAY, retry_empty=False):
    for i in range(attempts):
        try:
            text = path.read_text('utf8', errors='replace')
        except FileNotFoundError:
            if i + 1 < attempts:
                time.sleep(delay)
                continue
            return None
        except OSError:
            if i + 1 < attempts:
                time.sleep(delay)
                continue
            return None
        if retry_empty and not text.strip() and i + 1 < attempts:
            time.sleep(delay)
            continue
        return text
    return None


def _read_json(path, attempts=_RACE_ATTEMPTS, delay=_RACE_DELAY):
    if not path.is_file():
        return None
    for i in range(attempts):
        try:
            text = path.read_text('utf8')
            data = json.loads(text)
            if isinstance(data, dict):
                return data
        except FileNotFoundError:
            if i + 1 < attempts:
                time.sleep(delay)
                continue
            return None
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError):
            pass
        if i + 1 < attempts:
            time.sleep(delay)
    return None


def _read_result(folder):
    flag = folder / 'result'
    if not flag.is_file():
        return 'running'
    text = _read_text(flag, retry_empty=True)
    if text is None:
        return 'running'
    val = text.strip()
    return val if val else 'running'


def _is_terminal_state(state):
    return isinstance(state, str) and bool(state.strip()) and state.strip() not in NON_TERMINAL


def _can_continue(raw, state):
    conv = raw.get('conversation')
    has_conv = isinstance(conv,str) and re.fullmatch(r'[0-9a-fA-F-]{36}',conv)
    rnd = raw.get('round', 0)
    return (
        state in CONTINUE_STATES
        and has_conv
        and type(rnd) is int
        and 0 <= rnd < 2
    )


def _strip_worker_report(obj):
    if isinstance(obj, dict):
        return {k: _strip_worker_report(v) for k, v in obj.items() if k != 'worker_report'}
    if isinstance(obj, list):
        return [_strip_worker_report(v) for v in obj]
    return obj


def _read_error_sibling(folder):
    if not folder.name:
        return None
    ef = folder.with_name(f'{folder.name}.error.json')
    if not ef.is_file():
        return None
    data = _read_json(ef)
    if data is None:
        text = _read_text(ef, attempts=1)
        if text and text.strip():
            return {'state': 'failed', 'diagnostics': text.strip()[:400]}
        return None
    raw = dict(data)
    st = raw.get('state')
    if not isinstance(st, str) or not st.strip() or st.strip() in NON_TERMINAL:
        raw['state'] = 'failed'
    else:
        raw['state'] = st.strip()
    if not raw.get('diagnostics'):
        for key in ('error', 'message', 'reason', 'detail'):
            val = raw.get(key)
            if val is not None and val != '':
                raw['diagnostics'] = val
                break
    return raw


def _apply_recover(row, raw, folder, state):
    row['options'] = []
    if _is_terminal_state(state):
        row['options'] = ['restart']
        if _can_continue(raw, state):
            row['options'].append('continue')
        row['artifacts'] = [n for n in ARTIFACTS if (folder / n).exists()]


def inspect_job(folder, action='result'):
    folder = Path(folder)
    f = folder / 'status.json'
    raw = _read_json(f)
    if raw is None:
        if f.is_file():
            return dict(state='pending')
        raw = _read_error_sibling(folder)
        if raw is None:
            return dict(state='pending')
    st = raw.get('state')
    state = st.strip() if isinstance(st, str) and st.strip() else 'pending'
    row = {k: raw[k] for k in KEYS if k in raw}
    row['state'] = state
    if action == 'recover':
        _apply_recover(row, raw, folder, state)
    if action == 'result' and raw.get('artifact') == 'answer.md':
        ans = folder / 'answer.md'
        try:
            if ans.is_file() and ans.resolve().parent == folder.resolve() and ans.stat().st_nlink == 1:
                with ans.open(encoding='utf8', errors='replace') as h:
                    text = h.read(1201)
                row.update(worker_report=text[:1200], truncated=len(text) > 1200)
        except OSError:
            pass
    return row


def _discover_member_dirs(folder):
    out = folder / 'output'
    if not out.is_dir():
        return []
    try:
        out_real = out.resolve()
        entries = sorted(out.iterdir(), key=lambda p: p.name)
    except OSError:
        return []
    dirs = []
    for d in entries:
        try:
            if d.is_dir() and d.resolve().parent == out_real and (d / 'status.json').is_file():
                dirs.append(d)
        except OSError:
            continue
    if dirs:
        return dirs
    try:
        if (out / 'status.json').is_file():
            return [out]
    except OSError:
        pass
    return []


def _resolve_single_state(member_state, launcher):
    if not _is_terminal_state(launcher):
        return member_state
    if not _is_terminal_state(member_state):
        return launcher
    if member_state in SUCCESS_STATES and launcher not in SUCCESS_STATES:
        return launcher
    return member_state


def _resolve_multi_state(member_states, launcher):
    if not _is_terminal_state(launcher):
        return 'running'
    if launcher in ('cancelled', 'canceled', 'launch_failed'):
        return launcher
    non_ok = [s for s in member_states if _is_terminal_state(s) and s not in SUCCESS_STATES]
    unique_non_ok = set(non_ok)
    if len(unique_non_ok) == 1:
        return non_ok[0]
    if len(unique_non_ok) > 1:
        if launcher not in SUCCESS_STATES:
            return launcher
        for pri in ('failed', 'worker_failed', 'timeout', 'recovered_draft'):
            if pri in unique_non_ok:
                return pri
        return non_ok[0]
    if any(not _is_terminal_state(s) for s in member_states):
        return launcher
    if launcher not in SUCCESS_STATES:
        return launcher
    return member_states[0] if len(set(member_states)) == 1 else 'finished'


def plugin_job(folder, action='observe'):
    folder = Path(folder)
    if not _JOB_ID_RE.fullmatch(folder.name) or not folder.is_dir():
        raise ValueError()
    launcher = _read_result(folder)
    member_dirs = _discover_member_dirs(folder)
    member_action = 'recover' if action == 'recover' else 'observe'

    if not member_dirs:
        row = dict(job=folder.name, state=launcher, launcher=launcher)
        if action == 'recover':
            row['options'] = ['restart'] if _is_terminal_state(launcher) else []
            if _is_terminal_state(launcher):
                row['artifacts'] = []
        return _strip_worker_report(row)

    if len(member_dirs) == 1:
        d = member_dirs[0]
        row = inspect_job(d, member_action)
        resolved = _resolve_single_state(row['state'], launcher)
        row['job'] = folder.name
        row['launcher'] = launcher
        row['state'] = resolved
        if action == 'recover':
            if not _is_terminal_state(launcher):
                row['options'] = []
                row.pop('artifacts', None)
            else:
                raw = _read_json(d / 'status.json') or {}
                _apply_recover(row, raw, d, resolved)
        return _strip_worker_report(row)

    members = {}
    member_states = []
    for d in member_dirs:
        mrow = inspect_job(d, member_action)
        if action == 'recover' and not _is_terminal_state(launcher):
            mrow['options'] = []
            mrow.pop('artifacts', None)
        members[d.name] = mrow
        member_states.append(mrow['state'])

    state = _resolve_multi_state(member_states, launcher)
    row = dict(job=folder.name, state=state, launcher=launcher, members=members)
    if action == 'recover':
        row['options'] = ['restart'] if _is_terminal_state(launcher) else []
    return _strip_worker_report(row)


def wait(paths, seconds=300, any_done=False, plugin=False):
    paths = [Path(p) for p in paths]
    if not 1 <= len(paths) <= 8 or type(seconds) != int or not 0 <= seconds <= 600:
        raise ValueError()
    end = time.monotonic() + seconds
    while True:
        rows = [plugin_job(f, 'observe') if plugin else inspect_job(f, 'observe') for f in paths]
        if plugin:
            complete = [_is_terminal_state(r.get('launcher')) for r in rows]
        else:
            complete = [_is_terminal_state(r.get('state')) for r in rows]
        if (any if any_done else all)(complete):
            return dict(expired=False, jobs=rows)
        left = end - time.monotonic()
        if left <= 0:
            return dict(expired=True, jobs=rows)
        time.sleep(min(0.6, left))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('action', choices=['wait', 'observe', 'result', 'recover'])
    p.add_argument('paths', type=Path, nargs='+')
    p.add_argument('--seconds', type=int, default=300)
    p.add_argument('--any', action='store_true')
    a = p.parse_args()
    if a.action == 'wait':
        import guard, os
        if os.getenv('LUMI_RUN'):
            guard.count_wait(os.environ['LUMI_RUN'])
    print(json.dumps(
        wait(a.paths, a.seconds, a.any) if a.action == 'wait' else
        [inspect_job(f, a.action) for f in a.paths],
        ensure_ascii=False,
    ))
