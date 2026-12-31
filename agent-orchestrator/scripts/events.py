"""AGY NDJSON. Keep only final response and safe activity metadata."""
import json
import re
import threading
import time
from monitor import save
from lcc_bridge import hook

MAX_LINE_BYTES = 8 * 1024 * 1024
STDERR_CHUNK_BYTES = 8192
MAX_STDERR_BYTES = 65536
MAX_DRAIN_BYTES = 32 * 1024 * 1024
STDERR_JOIN_TIMEOUT = 2
PROGRESS_INTERVAL_SECONDS = 2
MAX_WARNINGS = 100

_TOOL_NAME_RE = re.compile(r'[\w.-]{1,50}')
_RESULT_EVENT_HINT_RE = re.compile(rb'"event"\s*:\s*"result(?:"|\\|$)')


def _reject_constant(_value):
    raise ValueError('invalid json constant')


def _init_warnings(state):
    raw_count = state.get('stream_warnings', 0)
    if type(raw_count) is int and raw_count > 0:
        count = min(raw_count, MAX_WARNINGS)
    else:
        count = 0
    state['stream_warnings'] = count
    return count


def _record_warning(state, count):
    if count < MAX_WARNINGS:
        count += 1
    state['stream_warnings'] = count
    return count


def _drain_stdout(stdout):
    drained_bytes = 0
    reached_eof = False
    try:
        while drained_bytes < MAX_DRAIN_BYTES:
            chunk = stdout.read(STDERR_CHUNK_BYTES)
            if not chunk:
                reached_eof = True
                break
            drained_bytes += len(chunk)
    except Exception:
        return
    if not reached_eof:
        close = getattr(stdout, 'close', None)
        if callable(close):
            try:
                close()
            except Exception:
                pass


def collect(child, out, state):
    tail = bytearray()
    tail_lock = threading.Lock()
    stderr = getattr(child, 'stderr', None)

    def drain():
        while block := stderr.read(STDERR_CHUNK_BYTES):
            with tail_lock:
                tail.extend(block)
                del tail[:-MAX_STDERR_BYTES]

    thread = threading.Thread(target=drain, daemon=True) if stderr is not None else None
    has_result = False
    result = None
    previous = 0
    warnings = _init_warnings(state)
    stdout = child.stdout
    stdout_eof = False
    primary_error = None

    if thread is not None:
        thread.start()
    try:
        while True:
            raw = stdout.readline(MAX_LINE_BYTES + 1)
            if not raw:
                stdout_eof = True
                break
            if len(raw) > MAX_LINE_BYTES:
                raise ValueError('oversized stream record')
            stripped = raw.strip()
            if not stripped:
                continue
            if not stripped.startswith(b'{'):
                warnings = _record_warning(state, warnings)
                continue
            parse_error = None
            try:
                text = stripped.decode('utf-8')
                obj = json.loads(text, parse_constant=_reject_constant)
            except (UnicodeDecodeError, ValueError, RecursionError):
                if _RESULT_EVENT_HINT_RE.search(stripped):
                    parse_error = (
                        'truncated final response'
                        if not raw.endswith(b'\n')
                        else 'malformed result event'
                    )
                else:
                    warnings = _record_warning(state, warnings)
                    continue
            if parse_error is not None:
                raise ValueError(parse_error)

            if 'event' not in obj or not isinstance(obj['event'], str):
                warnings = _record_warning(state, warnings)
                continue

            event = obj['event']
            if event == 'result':
                if has_result:
                    raise ValueError('duplicate result event')
                if 'result' not in obj or obj['result'] is None:
                    raise ValueError('malformed result event')
                result = obj['result']
                has_result = True
            elif event == 'step_update':
                step = obj.get('step_update')
                if not isinstance(step, dict):
                    warnings = _record_warning(state, warnings)
                    continue
                step_type = step.get('step_type')
                if step_type is not None and not isinstance(step_type, str):
                    warnings = _record_warning(state, warnings)
                    continue
                if step_type == 'tool':
                    name = step.get('tool_name', '')
                    state['last_tool'] = (
                        name if isinstance(name, str) and _TOOL_NAME_RE.fullmatch(name) else 'tool'
                    )
                    state['phase'] = '执行工具'
                else:
                    state['phase'] = '分析与生成'
                now = time.monotonic()
                if now - previous > PROGRESS_INTERVAL_SECONDS:
                    previous = now
                    save(out / 'status.json', state)
                    hook('update', out, state)

        if not has_result:
            raise ValueError('missing result event')
        payload = None
        try:
            payload = json.dumps(result, allow_nan=False).encode()
        except (TypeError, ValueError, RecursionError):
            payload = None
        if payload is None:
            raise ValueError('malformed result event')
    except BaseException as exc:
        primary_error = exc
        raise
    finally:
        if primary_error is None or isinstance(primary_error, Exception):
            if not stdout_eof:
                _drain_stdout(stdout)
            try:
                child.wait()
            except Exception:
                if primary_error is None:
                    raise
        if thread is not None:
            thread.join(STDERR_JOIN_TIMEOUT)
        state.pop('phase', None)

    with tail_lock:
        stderr_tail = bytes(tail)
    return payload, stderr_tail

