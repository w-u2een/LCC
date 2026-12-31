"""Unit tests for jobs.py covering plugin discovery, waiting, races, errors, and recover."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import jobs


JOB_A = '0123456789abcdef01234567'
JOB_B = 'fedcba9876543210fedcba98'


def _write_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding='utf8')


def _contains_key(obj, key):
    if isinstance(obj, dict):
        if key in obj:
            return True
        return any(_contains_key(v, key) for v in obj.values())
    if isinstance(obj, list):
        return any(_contains_key(v, key) for v in obj)
    return False


class TestPluginDiscoveryAndState(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def _make_plugin_job(self, job_id=JOB_A):
        d = self.root / job_id
        d.mkdir(parents=True, exist_ok=True)
        return d

    def test_discover_agy_single_includes_metadata(self):
        j = self._make_plugin_job()
        _write_json(j / 'output' / 'agy' / 'status.json', {
            'state': 'timeout',
            'model': 'gemini-pro',
            'effort': 'high',
            'phase': 'verify',
            'wall_seconds': 300,
            'host': 'agy',
            'round': 1,
        })
        (j / 'result').write_text('worker_failed\n', encoding='utf8')

        row = jobs.plugin_job(j, action='observe')
        self.assertEqual(row['job'], JOB_A)
        self.assertEqual(row['state'], 'timeout')
        self.assertEqual(row['launcher'], 'worker_failed')
        self.assertEqual(row['model'], 'gemini-pro')
        self.assertEqual(row['effort'], 'high')
        self.assertEqual(row['phase'], 'verify')
        self.assertEqual(row['wall_seconds'], 300)
        self.assertEqual(row['host'], 'agy')
        self.assertNotIn('members', row)

    def test_discover_flat_output_status_single(self):
        j = self._make_plugin_job()
        _write_json(j / 'output' / 'status.json', {
            'state': 'recovered_draft',
            'model': 'claude',
            'delivery': 'draft',
            'round': 1,
        })
        (j / 'result').write_text('finished', encoding='utf8')

        row = jobs.plugin_job(j)
        self.assertEqual(row['job'], JOB_A)
        self.assertEqual(row['state'], 'recovered_draft')
        self.assertEqual(row['launcher'], 'finished')
        self.assertEqual(row['model'], 'claude')
        self.assertEqual(row['delivery'], 'draft')
        self.assertNotIn('members', row)

    def test_discover_dsh_multiple_members_preserves_states(self):
        j = self._make_plugin_job()
        _write_json(j / 'output' / 'carbon' / 'status.json', {
            'state': 'finished',
            'model': 'm-carbon',
            'wall_seconds': 42,
        })
        _write_json(j / 'output' / 'neon' / 'status.json', {
            'state': 'timeout',
            'model': 'm-neon',
            'wall_seconds': 300,
            'round': 1,
        })
        (j / 'result').write_text('worker_failed', encoding='utf8')

        row = jobs.plugin_job(j, action='observe')
        self.assertEqual(row['job'], JOB_A)
        self.assertEqual(row['launcher'], 'worker_failed')
        self.assertEqual(row['state'], 'timeout')
        self.assertIn('members', row)
        self.assertEqual(set(row['members'].keys()), {'carbon', 'neon'})
        self.assertEqual(row['members']['carbon']['state'], 'finished')
        self.assertEqual(row['members']['neon']['state'], 'timeout')

    def test_dsh_multiple_recovered_draft_with_finished_launcher(self):
        j = self._make_plugin_job()
        _write_json(j / 'output' / 'a' / 'status.json', {'state': 'finished'})
        _write_json(j / 'output' / 'b' / 'status.json', {'state': 'recovered_draft'})
        (j / 'result').write_text('finished', encoding='utf8')

        row = jobs.plugin_job(j)
        self.assertEqual(row['state'], 'recovered_draft')
        self.assertEqual(row['launcher'], 'finished')
        self.assertEqual(row['members']['b']['state'], 'recovered_draft')

    def test_worker_stuck_running_when_launcher_failed(self):
        j = self._make_plugin_job()
        _write_json(j / 'output' / 'agy' / 'status.json', {'state': 'running', 'model': 'm1'})
        (j / 'result').write_text('cancelled\n', encoding='utf8')

        row = jobs.plugin_job(j)
        self.assertEqual(row['state'], 'cancelled')
        self.assertEqual(row['launcher'], 'cancelled')

    def test_no_status_yet_with_launch_failed(self):
        j = self._make_plugin_job()
        (j / 'result').write_text('launch_failed', encoding='utf8')

        row = jobs.plugin_job(j)
        self.assertEqual(row['job'], JOB_A)
        self.assertEqual(row['state'], 'launch_failed')
        self.assertEqual(row['launcher'], 'launch_failed')

    def test_invalid_plugin_folder_raises_value_error(self):
        bad = self.root / 'not-a-24-hex-id'
        bad.mkdir()
        with self.assertRaises(ValueError):
            jobs.plugin_job(bad)
        missing = self.root / JOB_B
        with self.assertRaises(ValueError):
            jobs.plugin_job(missing)


class TestPluginResultAndWaiting(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def _make_plugin_job(self, job_id=JOB_A):
        d = self.root / job_id
        d.mkdir(parents=True, exist_ok=True)
        return d

    def test_missing_or_empty_result_is_not_terminal(self):
        j = self._make_plugin_job()
        _write_json(j / 'output' / 'agy' / 'status.json', {'state': 'finished'})

        # Missing result file
        res_missing = jobs.wait([j], seconds=0, plugin=True)
        self.assertTrue(res_missing['expired'])
        self.assertEqual(res_missing['jobs'][0]['launcher'], 'running')

        # Empty result file
        (j / 'result').write_text('', encoding='utf8')
        res_empty = jobs.wait([j], seconds=0, plugin=True)
        self.assertTrue(res_empty['expired'])
        self.assertEqual(res_empty['jobs'][0]['launcher'], 'running')

        # Whitespace-only result file
        (j / 'result').write_text('  \r\n\t ', encoding='utf8')
        res_ws = jobs.wait([j], seconds=0, plugin=True)
        self.assertTrue(res_ws['expired'])
        self.assertEqual(res_ws['jobs'][0]['launcher'], 'running')

    def test_all_plugin_result_values_are_terminal(self):
        values = [
            'finished',
            'failed',
            'cancelled',
            'worker_failed',
            'launch_failed',
            'oom_killed',
            'crashed',
        ]
        for val in values:
            with self.subTest(result=val):
                j = self._make_plugin_job()
                (j / 'result').write_text(f'{val}\n', encoding='utf8')
                res = jobs.wait([j], seconds=0, plugin=True)
                self.assertFalse(res['expired'])
                self.assertEqual(res['jobs'][0]['launcher'], val)
                self.assertEqual(res['jobs'][0]['state'], val)

    def test_wait_any_done_vs_all_done_plugin(self):
        ja = self._make_plugin_job(JOB_A)
        jb = self._make_plugin_job(JOB_B)
        (ja / 'result').write_text('finished', encoding='utf8')
        (jb / 'result').write_text('', encoding='utf8')

        res_any = jobs.wait([ja, jb], seconds=0, any_done=True, plugin=True)
        self.assertFalse(res_any['expired'])

        res_all = jobs.wait([ja, jb], seconds=0, any_done=False, plugin=True)
        self.assertTrue(res_all['expired'])

    def test_worker_report_never_exposed_in_plugin_even_nested(self):
        # Single member with answer.md and nested worker_report in diagnostics
        j1 = self._make_plugin_job(JOB_A)
        agy_dir = j1 / 'output' / 'agy'
        _write_json(agy_dir / 'status.json', {
            'state': 'finished',
            'artifact': 'answer.md',
            'diagnostics': {
                'worker_report': 'top-secret-nested',
                'items': [{'worker_report': 'deep-secret', 'ok': True}],
            },
        })
        (agy_dir / 'answer.md').write_text('Actual answer report body', encoding='utf8')
        (j1 / 'result').write_text('finished', encoding='utf8')

        # Direct CLI inspect_job('result') still keeps API compatibility with worker_report
        cli_row = jobs.inspect_job(agy_dir, action='result')
        self.assertIn('worker_report', cli_row)
        self.assertEqual(cli_row['worker_report'], 'Actual answer report body')

        # Plugin helper must NEVER expose worker_report on result or observe
        for act in ('observe', 'result', 'recover'):
            prow = jobs.plugin_job(j1, action=act)
            self.assertFalse(_contains_key(prow, 'worker_report'), f'leaked in single {act}')
            self.assertNotIn('truncated', prow)
        self.assertEqual(prow['diagnostics'], {'items': [{'ok': True}]})

        # Multi-member with nested worker_report in members and diagnostics
        j2 = self._make_plugin_job(JOB_B)
        for name in ('m1', 'm2'):
            mdir = j2 / 'output' / name
            _write_json(mdir / 'status.json', {
                'state': 'finished',
                'artifact': 'answer.md',
                'diagnostics': {'worker_report': f'secret-{name}', 'code': 0},
            })
            (mdir / 'answer.md').write_text(f'report-{name}', encoding='utf8')
        (j2 / 'result').write_text('finished', encoding='utf8')

        for act in ('observe', 'result', 'recover'):
            mrow = jobs.plugin_job(j2, action=act)
            self.assertFalse(_contains_key(mrow, 'worker_report'), f'leaked in multi {act}')
        wres = jobs.wait([j1, j2], seconds=0, plugin=True)
        self.assertFalse(_contains_key(wres, 'worker_report'))


class TestCliErrorSiblingAndRaces(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_cli_failed_before_status_uses_sibling_error_json(self):
        job_dir = self.root / 'run-401'
        # Folder does not even exist yet, only sibling <id>.error.json
        _write_json(self.root / 'run-401.error.json', {
            'error': 'CLI failed to spawn worker',
            'host': 'local',
        })

        row = jobs.inspect_job(job_dir, action='observe')
        self.assertEqual(row['state'], 'failed')
        self.assertEqual(row['diagnostics'], 'CLI failed to spawn worker')
        self.assertEqual(row['host'], 'local')

        res = jobs.wait([job_dir], seconds=0, plugin=False)
        self.assertFalse(res['expired'])
        self.assertEqual(res['jobs'][0]['state'], 'failed')

    def test_cli_sibling_error_preserves_explicit_state(self):
        job_dir = self.root / 'run-402'
        job_dir.mkdir()
        _write_json(self.root / 'run-402.error.json', {
            'state': 'launch_failed',
            'diagnostics': 'bad binary path',
        })

        row = jobs.inspect_job(job_dir, action='recover')
        self.assertEqual(row['state'], 'launch_failed')
        self.assertEqual(row['diagnostics'], 'bad binary path')
        self.assertEqual(row['options'], ['restart'])

    def test_status_json_takes_precedence_over_sibling_error(self):
        job_dir = self.root / 'run-403'
        _write_json(job_dir / 'status.json', {'state': 'finished', 'model': 'm1'})
        _write_json(self.root / 'run-403.error.json', {'error': 'stale error'})

        row = jobs.inspect_job(job_dir, action='observe')
        self.assertEqual(row['state'], 'finished')
        self.assertEqual(row['model'], 'm1')

    def test_transient_status_json_race_recovers(self):
        job_dir = self.root / 'run-race'
        status_path = job_dir / 'status.json'
        _write_json(status_path, {'state': 'finished'})

        real_read_text = Path.read_text
        calls = {'n': 0}

        def flaky_read(self_path, *args, **kwargs):
            if self_path == status_path:
                calls['n'] += 1
                if calls['n'] == 1:
                    return '{"state":'  # partial write race
                if calls['n'] == 2:
                    raise PermissionError('transient lock')
            return real_read_text(self_path, *args, **kwargs)

        with mock.patch.object(Path, 'read_text', flaky_read), \
             mock.patch.object(jobs.time, 'sleep', lambda _s: None):
            row = jobs.inspect_job(job_dir, action='observe')

        self.assertEqual(row['state'], 'finished')
        self.assertEqual(calls['n'], 3)

    def test_persistent_corrupt_status_json_does_not_hang(self):
        job_dir = self.root / 'run-corrupt'
        job_dir.mkdir()
        (job_dir / 'status.json').write_text('{not valid json', encoding='utf8')

        with mock.patch.object(jobs.time, 'sleep', lambda _s: None):
            row = jobs.inspect_job(job_dir, action='observe')
            self.assertEqual(row['state'], 'pending')
            res = jobs.wait([job_dir], seconds=0, plugin=False)
            self.assertTrue(res['expired'])
            self.assertEqual(res['jobs'][0]['state'], 'pending')

    def test_transient_empty_result_file_recovers(self):
        j = self.root / JOB_A
        _write_json(j / 'output' / 'agy' / 'status.json', {'state': 'timeout'})
        result_path = j / 'result'
        result_path.write_text('worker_failed', encoding='utf8')

        real_read_text = Path.read_text
        calls = {'n': 0}

        def flaky_read(self_path, *args, **kwargs):
            if self_path == result_path:
                calls['n'] += 1
                if calls['n'] == 1:
                    return ''  # writer opened file, not flushed yet
            return real_read_text(self_path, *args, **kwargs)

        with mock.patch.object(Path, 'read_text', flaky_read), \
             mock.patch.object(jobs.time, 'sleep', lambda _s: None):
            res = jobs.wait([j], seconds=0, plugin=True)

        self.assertFalse(res['expired'])
        self.assertEqual(res['jobs'][0]['launcher'], 'worker_failed')
        self.assertEqual(res['jobs'][0]['state'], 'timeout')
        self.assertEqual(calls['n'], 2)


class TestRecoverOptions(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def _inspect_recover(self, name, payload):
        d = self.root / name
        _write_json(d / 'status.json', payload)
        return jobs.inspect_job(d, action='recover')

    def test_continue_suggested_only_for_eligible_state_with_conversation_and_round_lt_2(self):
        for st in ('timeout', 'recovered_draft', 'failed', 'completed'):
            for rnd in (0, 1):
                with self.subTest(state=st, round=rnd):
                    row = self._inspect_recover(f'{st}-{rnd}', {
                        'state': st,
                        'conversation': 'ab123456-2222-3333-4444-555555555555',
                        'round': rnd,
                    })
                    self.assertEqual(row['options'], ['restart', 'continue'])

    def test_continue_not_suggested_when_round_ge_2_or_no_conversation(self):
        row_r2 = self._inspect_recover('r2', {
            'state': 'timeout',
            'conversation': 'ab123456-2222-3333-4444-555555555555',
            'round': 2,
        })
        self.assertEqual(row_r2['options'], ['restart'])

        row_no_conv = self._inspect_recover('no-conv', {
            'state': 'recovered_draft',
            'round': 0,
        })
        self.assertEqual(row_no_conv['options'], ['restart'])

        row_blank_conv = self._inspect_recover('blank-conv', {
            'state': 'timeout',
            'conversation': '   ',
            'round': 0,
        })
        self.assertEqual(row_blank_conv['options'], ['restart'])

    def test_continue_not_suggested_for_ineligible_terminal_states(self):
        for st in ('finished', 'done', 'worker_failed', 'cancelled', 'launch_failed'):
            with self.subTest(state=st):
                row = self._inspect_recover(f'inelig-{st}', {
                    'state': st,
                    'conversation': 'ab123456-2222-3333-4444-555555555555',
                    'round': 0,
                })
                self.assertEqual(row['options'], ['restart'])

    def test_active_states_have_no_recover_options(self):
        for st in ('pending', 'prepared', 'running'):
            with self.subTest(state=st):
                row = self._inspect_recover(f'active-{st}', {
                    'state': st,
                    'conversation': 'ab123456-2222-3333-4444-555555555555',
                    'round': 0,
                })
                self.assertEqual(row['options'], [])

    def test_plugin_recover_respects_launcher_and_eligible_state(self):
        j = self.root / JOB_A
        _write_json(j / 'output' / 'agy' / 'status.json', {
            'state': 'timeout',
            'conversation': 'ab123456-2222-3333-4444-555555555555',
            'round': 1,
        })
        # While launcher has no result yet, options must be empty
        row_running = jobs.plugin_job(j, action='recover')
        self.assertEqual(row_running['options'], [])

        # Once launcher writes result, timeout + conversation + round < 2 gets continue
        (j / 'result').write_text('worker_failed', encoding='utf8')
        row_done = jobs.plugin_job(j, action='recover')
        self.assertEqual(row_done['state'], 'timeout')
        self.assertEqual(row_done['launcher'], 'worker_failed')
        self.assertEqual(row_done['options'], ['restart', 'continue'])


if __name__ == '__main__':
    unittest.main()
