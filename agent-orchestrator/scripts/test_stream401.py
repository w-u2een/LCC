"""Unit tests for hardened NDJSON stream collector in events.py."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import types
import unittest
from unittest import mock


def _import_events():
    created = []
    for name, attr, func in (
        ('monitor', 'save', lambda _path, _state: None),
        ('lcc_bridge', 'hook', lambda _event, _out, _state: None),
    ):
        if name not in sys.modules and importlib.util.find_spec(name) is None:
            stub = types.ModuleType(name)
            setattr(stub, attr, func)
            sys.modules[name] = stub
            created.append(name)
    try:
        import events as mod
        return mod
    finally:
        for name in created:
            sys.modules.pop(name, None)


events = _import_events()


class FakeChild:
    def __init__(self, stdout_data, stderr_data=b''):
        self.stdout = io.BytesIO(stdout_data)
        self.stderr = io.BytesIO(stderr_data)
        self.wait_calls = 0

    def wait(self):
        self.wait_calls += 1
        return 0


class InfiniteStdout:
    def __init__(self):
        self.reads = 0
        self.closed = False

    def read(self, size):
        self.reads += 1
        return b'x' * size

    def close(self):
        self.closed = True


class StreamCollectorTests(unittest.TestCase):
    def setUp(self):
        self.out = Path('fake_out')
        self.saved = []
        self.hooks = []

        def fake_save(path, state):
            self.saved.append((path, dict(state)))

        def fake_hook(event, out, state):
            self.hooks.append((event, out, dict(state)))

        save_patch = mock.patch.object(events, 'save', side_effect=fake_save)
        hook_patch = mock.patch.object(events, 'hook', side_effect=fake_hook)
        save_patch.start()
        hook_patch.start()
        self.addCleanup(save_patch.stop)
        self.addCleanup(hook_patch.stop)

    def test_valid_stream_progress_throttling_and_return_tuple(self):
        stdout_data = b''.join([
            b'{"event":"step_update","step_update":{"step_type":"tool","tool_name":"read_file"}}\n',
            b'{"event":"step_update","step_update":{"step_type":"tool","tool_name":"../secret/path"}}\n',
            b'{"event":"step_update","step_update":{"step_type":"thinking"}}\n',
            b'{"event":"result","result":{"answer":"ok"}}\n',
        ])
        child = FakeChild(stdout_data, b'minor notice')
        state = {}
        with mock.patch.object(events.time, 'monotonic', side_effect=[10.0, 11.0, 13.0]):
            result = events.collect(child, self.out, state)

        self.assertIsInstance(result, tuple)
        self.assertEqual(len(result), 2)
        payload, stderr_tail = result
        self.assertIsInstance(payload, bytes)
        self.assertIsInstance(stderr_tail, bytes)
        self.assertEqual(json.loads(payload), {'answer': 'ok'})
        self.assertEqual(stderr_tail, b'minor notice')
        self.assertEqual(child.wait_calls, 1)
        self.assertEqual(child.stdout.read(), b'')
        self.assertEqual(child.stderr.read(), b'')
        self.assertEqual(state['last_tool'], 'tool')
        self.assertEqual(state['stream_warnings'], 0)
        self.assertNotIn('phase', state)
        self.assertEqual(len(self.saved), 2)
        self.assertEqual(len(self.hooks), 2)
        self.assertEqual(self.saved[0][0], self.out / 'status.json')
        self.assertEqual(self.saved[0][1]['last_tool'], 'read_file')
        self.assertEqual(self.saved[0][1]['phase'], '\u6267\u884c\u5de5\u5177')
        self.assertEqual(self.saved[1][1]['last_tool'], 'tool')
        self.assertEqual(self.saved[1][1]['phase'], '\u5206\u6790\u4e0e\u751f\u6210')
        self.assertEqual(self.hooks[0][0], 'update')
        self.assertEqual(self.hooks[0][1], self.out)

    def test_ignores_banners_and_blank_lines_with_warning_count(self):
        stdout_data = b''.join([
            b'\n',
            b'   \t\r\n',
            b'AGY CLI v1.0 starting up\n',
            b'[INFO] connecting to backend\n',
            b'\x80\x81 non-utf8 banner\n',
            b'DEBUG: saw {"event":"result","result":"ignored"}\n',
            b'[1, 2, 3]\n',
            b'"plain json string"\n',
            b'{"event":"result","result":{"ok":true}}\r\n',
            b'\r\n',
            b'CLI shutdown complete\n',
        ])
        child = FakeChild(stdout_data)
        state = {}
        payload, stderr_tail = events.collect(child, self.out, state)

        self.assertEqual(json.loads(payload), {'ok': True})
        self.assertEqual(stderr_tail, b'')
        self.assertEqual(state['stream_warnings'], 7)
        self.assertEqual(child.wait_calls, 1)
        self.assertNotIn('phase', state)

    def test_handles_malformed_non_final_events_and_unknown_event(self):
        deeply_nested = b'{"a":' + (b'[' * 1500) + (b']' * 1500) + b'}\n'
        stdout_data = b''.join([
            b'{"event":"init","version":1}\n',
            b'{"event":"step_update","step_update":{"step_type":"tool"\n',
            b'{"event":"step_update"}\n',
            b'{"event":"step_update","step_update":"oops"}\n',
            b'{"event":"step_update","step_update":{"step_type":123}}\n',
            b'{"msg":"missing event key"}\n',
            b'{"event":42}\n',
            b'{"event":"result_meta","broken":\n',
            deeply_nested,
            b'{"event":"step_update","step_update":{"step_type":"tool","tool_name":"valid_tool"}}\n',
            b'{"event":"result","result":"done"}',
        ])
        child = FakeChild(stdout_data)
        state = {}
        with mock.patch.object(events.time, 'monotonic', return_value=10.0):
            payload, _ = events.collect(child, self.out, state)

        self.assertEqual(json.loads(payload), 'done')
        self.assertEqual(state['stream_warnings'], 8)
        self.assertEqual(state['last_tool'], 'valid_tool')
        self.assertEqual(len(self.saved), 1)
        self.assertEqual(self.saved[0][1]['last_tool'], 'valid_tool')
        self.assertNotIn('phase', state)

    def test_bounded_stream_warnings_and_initial_state_sanitization(self):
        banners = b'AGY banner line\n' * (events.MAX_WARNINGS + 150)
        child = FakeChild(banners + b'{"event":"result","result":true}\n')
        state = {}
        payload, _ = events.collect(child, self.out, state)

        self.assertEqual(json.loads(payload), True)
        self.assertIs(type(state['stream_warnings']), int)
        self.assertEqual(state['stream_warnings'], events.MAX_WARNINGS)

        child_pre = FakeChild(b'banner\n{"event":"result","result":false}\n')
        state_pre = {'stream_warnings': events.MAX_WARNINGS - 1}
        events.collect(child_pre, self.out, state_pre)
        self.assertEqual(state_pre['stream_warnings'], events.MAX_WARNINGS)

        for bad_initial in (True, -5, 'invalid'):
            child_bad = FakeChild(b'{"event":"result","result":0}\n')
            state_bad = {'stream_warnings': bad_initial}
            events.collect(child_bad, self.out, state_bad)
            self.assertIs(type(state_bad['stream_warnings']), int)
            self.assertEqual(state_bad['stream_warnings'], 0)

    def test_falsy_valid_results_are_accepted(self):
        for expected in ('', {}, [], 0, False):
            with self.subTest(expected=expected):
                line = json.dumps({'event': 'result', 'result': expected}).encode() + b'\n'
                child = FakeChild(line)
                state = {}
                payload, _ = events.collect(child, self.out, state)
                self.assertEqual(json.loads(payload), expected)
                self.assertEqual(state['stream_warnings'], 0)

    def test_oversized_line_fails_closed_and_drains(self):
        oversized = (
            b'{"event":"result","result":"'
            + (b'a' * events.MAX_LINE_BYTES)
            + b'"}\n'
            + b'{"event":"result","result":"trailing"}\n'
        )
        child = FakeChild(oversized, b'err-oversized')
        state = {'phase': 'stale'}
        with self.assertRaises(ValueError) as ctx:
            events.collect(child, self.out, state)

        self.assertEqual(str(ctx.exception), 'oversized stream record')
        self.assertEqual(child.stdout.read(), b'')
        self.assertEqual(child.stderr.read(), b'')
        self.assertEqual(child.wait_calls, 1)
        self.assertNotIn('phase', state)

    def test_exact_max_line_bytes_is_allowed(self):
        prefix = b'{"event":"result","result":"'
        suffix = b'"}\n'
        pad_len = events.MAX_LINE_BYTES - len(prefix) - len(suffix)
        line = prefix + (b'a' * pad_len) + suffix
        self.assertEqual(len(line), events.MAX_LINE_BYTES)
        child = FakeChild(line)
        state = {}
        payload, _ = events.collect(child, self.out, state)

        self.assertEqual(json.loads(payload), 'a' * pad_len)
        self.assertEqual(child.wait_calls, 1)

    def test_truncated_final_response_fails_closed(self):
        cases = [
            (b'{"event":"result","result":{"text":"partial', 'truncated final response'),
            (b'{"event":"result","result":"partial\n', 'malformed result event'),
            (b'{"event":"result","result":"\xff', 'truncated final response'),
            (
                b'{"event":"result","result":{"ok":true}}\n'
                b'{"event":"result","result":"cut',
                'truncated final response',
            ),
        ]
        for data, expected_msg in cases:
            with self.subTest(expected_msg=expected_msg, data=data):
                child = FakeChild(data, b'err-trunc')
                state = {'phase': 'stale'}
                with self.assertRaises(ValueError) as ctx:
                    events.collect(child, self.out, state)
                self.assertEqual(str(ctx.exception), expected_msg)
                self.assertIsNone(ctx.exception.__cause__)
                self.assertIsNone(ctx.exception.__context__)
                self.assertEqual(child.stdout.read(), b'')
                self.assertEqual(child.stderr.read(), b'')
                self.assertEqual(child.wait_calls, 1)
                self.assertNotIn('phase', state)

    def test_malformed_structured_final_and_missing_result_fail_closed(self):
        cases = [
            (b'', 'missing result event'),
            (b'\n   \n', 'missing result event'),
            (b'banner\n{"event":"step_update","step_update":{"step_type":"thinking"}}\n', 'missing result event'),
            (b'{"event":"result"}\n', 'malformed result event'),
            (b'{"event":"result","result":null}\n', 'malformed result event'),
            (b'{"event":"result","result":NaN}\n', 'malformed result event'),
            (b'{"event":"result","result":{"x":1e999}}\n', 'malformed result event'),
            (b'{"event":"result","result":"ok"} trailing\n', 'malformed result event'),
        ]
        for data, expected_msg in cases:
            with self.subTest(expected_msg=expected_msg, data=data):
                child = FakeChild(data, b'err-final')
                state = {}
                with self.assertRaises(ValueError) as ctx:
                    events.collect(child, self.out, state)
                self.assertEqual(str(ctx.exception), expected_msg)
                self.assertIsNone(ctx.exception.__cause__)
                self.assertIsNone(ctx.exception.__context__)
                self.assertEqual(child.stdout.read(), b'')
                self.assertEqual(child.stderr.read(), b'')
                self.assertEqual(child.wait_calls, 1)
                self.assertNotIn('phase', state)

    def test_duplicate_result_fails_closed_and_drains_remaining(self):
        cases = [
            b'{"event":"result","result":{"n":1}}\n{"event":"result","result":{"n":2}}\ntrailing\n',
            b'{"event":"result","result":{"n":1}}\n{"event":"result","result":{"n":1}}\n',
            b'{"event":"result","result":{"n":1}}\n{"event":"result"}\n',
        ]
        for data in cases:
            with self.subTest(data=data):
                child = FakeChild(data, b'err-dup')
                state = {}
                with self.assertRaises(ValueError) as ctx:
                    events.collect(child, self.out, state)
                self.assertEqual(str(ctx.exception), 'duplicate result event')
                self.assertEqual(child.stdout.read(), b'')
                self.assertEqual(child.stderr.read(), b'')
                self.assertEqual(child.wait_calls, 1)
                self.assertNotIn('phase', state)

    def test_bounded_stderr_keeps_tail(self):
        stderr_data = (b'A' * (events.MAX_STDERR_BYTES + 4096)) + b'END_MARK'
        child = FakeChild(b'{"event":"result","result":"ok"}\n', stderr_data)
        state = {}
        payload, stderr_tail = events.collect(child, self.out, state)

        self.assertEqual(json.loads(payload), 'ok')
        self.assertEqual(len(stderr_tail), events.MAX_STDERR_BYTES)
        self.assertTrue(stderr_tail.endswith(b'END_MARK'))
        self.assertEqual(child.stderr.read(), b'')

    def test_no_private_content_in_logs_state_or_errors(self):
        stdout_data = b''.join([
            b'SECRET_BANNER_401\n',
            b'{"event":"step_update","secret":"SECRET_STEP_401"\n',
            b'{"event":"result","result":"SECRET_FINAL_401',
        ])
        child = FakeChild(stdout_data, b'SECRET_STDERR_401')
        state = {}
        captured_out = io.StringIO()
        captured_err = io.StringIO()
        with contextlib.redirect_stdout(captured_out), contextlib.redirect_stderr(captured_err):
            with self.assertRaises(ValueError) as ctx:
                events.collect(child, self.out, state)

        self.assertEqual(captured_out.getvalue(), '')
        self.assertEqual(captured_err.getvalue(), '')
        self.assertEqual(state['stream_warnings'], 2)
        for secret in ('SECRET_BANNER_401', 'SECRET_STEP_401', 'SECRET_FINAL_401', 'SECRET_STDERR_401'):
            self.assertNotIn(secret, repr(state))
            self.assertNotIn(secret, str(ctx.exception))
        self.assertIsNone(ctx.exception.__cause__)
        self.assertIsNone(ctx.exception.__context__)

    def test_drain_stdout_stops_and_closes_when_cap_exceeded(self):
        stream = InfiniteStdout()
        with mock.patch.object(events, 'MAX_DRAIN_BYTES', events.STDERR_CHUNK_BYTES * 2):
            events._drain_stdout(stream)

        self.assertEqual(stream.reads, 2)
        self.assertTrue(stream.closed)


if __name__ == '__main__':
    unittest.main()
