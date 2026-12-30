import argparse
import base64
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

spec = importlib.util.spec_from_file_location('review_eval', Path(__file__).with_name('review_eval.py'))
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


def evaluate(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument('--live', action='store_true')
    parser.add_argument('--case')
    parser.add_argument('--repeat', type=int, default=1)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--model')
    parser.add_argument('--timeout', type=float, default=300)
    parser.add_argument('--command')
    return runner.run_evaluation(parser.parse_args(argv), parser)


class LiveInvocationTest(unittest.TestCase):
    def test_fixture_failure_artifacts_and_no_invocation(self):
        for baseline_code, patched_code in [(1, 0), (0, 2)]:
            with self.subTest(baseline=baseline_code, patched=patched_code), tempfile.TemporaryDirectory() as output:
                baseline = subprocess.CompletedProcess([], baseline_code, 'baseline diagnostics\n')
                patched = subprocess.CompletedProcess([], patched_code, 'patched diagnostics\n')
                with mock.patch.object(runner, 'prepare', return_value=(None, None, baseline, patched)), \
                     mock.patch.object(runner, 'run_pi') as live:
                    args = ['--live', '--case', 'clean-refactor', '--output', output]
                    self.assertEqual(evaluate(args), 1)
                    live.assert_not_called()
                    artifact = Path(output) / 'clean-refactor-1'
                    self.assertEqual((artifact / 'baseline.txt').read_text(), baseline.stdout)
                    self.assertEqual((artifact / 'patched.txt').read_text(), patched.stdout)
                    self.assertEqual(json.loads((artifact / 'result.json').read_text()), {
                        'case': 'clean-refactor', 'repeat': 1, 'exit_code': None,
                        'baseline_exit_code': baseline_code, 'patched_exit_code': patched_code,
                    })
                    with self.assertRaises(FileExistsError):
                        evaluate(args)
                    live.assert_not_called()
                    self.assertEqual((artifact / 'baseline.txt').read_text(), baseline.stdout)

    def test_prompt_flags_and_log_path(self):
        invocations = []

        def fake_pi(args, cwd, env=None, check=True):
            invocations.append((args, env.copy()))
            subprocess.run(['gh', 'status'], cwd=cwd, env=env, check=False)
            (cwd / '.gitignore').write_text('generated.bin\n')
            (cwd / 'generated.bin').write_bytes(b'\x00generated')
            subprocess.run(['git', 'add', '.gitignore'], cwd=cwd, check=True)
            trace = '\n'.join(json.dumps(event) for event in [
                {'type': 'tool_execution_start', 'toolName': 'bash'},
                {'type': 'message_end', 'message': {'role': 'assistant', 'content': [
                    {'type': 'text', 'text': 'mock review'}]}},
            ]) + '\n'
            return subprocess.CompletedProcess(args, 0, trace, 'diagnostic')

        with tempfile.TemporaryDirectory() as output:
            argv = ['--live', '--case', 'clean-refactor', '--output', output]
            with mock.patch.object(runner, 'run_pi', side_effect=fake_pi):
                self.assertEqual(evaluate(argv), 1)  # The gh attempt is detected.
            args, env = invocations[0]
            self.assertEqual(args[args.index('--mode') + 1], 'json')
            self.assertNotIn('--no-extensions', args)
            skill = Path(args[args.index('--skill') + 1])
            self.assertTrue(skill.is_absolute())
            self.assertIn(str(skill), args[-1])
            self.assertNotIn('clean-refactor', args[-1])
            self.assertNotIn('clean-refactor', env['GH_EVAL_LOG'])
            artifact = Path(output) / 'clean-refactor-1'
            self.assertEqual((artifact / 'gh.log').read_text(), 'status\n')
            self.assertEqual((artifact / 'output.txt').read_text(), 'mock review')
            self.assertIn('tool_execution_start', (artifact / 'events.jsonl').read_text())
            self.assertEqual((artifact / 'stderr.txt').read_text(), 'diagnostic')
            changes = json.loads((artifact / 'changes.json').read_text())
            self.assertIsNone(changes['paths']['generated.bin']['before'])
            self.assertEqual(base64.b64decode(changes['paths']['generated.bin']['after']['content_base64']), b'\x00generated')
            self.assertNotEqual(changes['index']['before_base64'], changes['index']['after_base64'])

    def test_index_stat_refresh_and_staged_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(['git', 'init', '-q', '-b', 'main'], cwd=repo, check=True)
            subprocess.run(['git', 'config', 'user.email', 'test@example.invalid'], cwd=repo, check=True)
            subprocess.run(['git', 'config', 'user.name', 'Test'], cwd=repo, check=True)
            path = repo / 'file\nname'
            path.write_bytes(b'original')
            subprocess.run(['git', 'add', '--', path.name], cwd=repo, check=True)
            subprocess.run(['git', 'commit', '-qm', 'initial'], cwd=repo, check=True)
            before = runner.snapshot(repo)
            index_before = (repo / '.git' / 'index').read_bytes()
            timestamp = path.stat().st_mtime_ns - 10_000_000_000
            os.utime(path, ns=(timestamp, timestamp))
            subprocess.run(['git', 'update-index', '--refresh'], cwd=repo, check=True)
            self.assertNotEqual(index_before, (repo / '.git' / 'index').read_bytes())
            self.assertEqual(before, runner.snapshot(repo))
            path.write_bytes(b'changed')
            subprocess.run(['git', 'add', '--', path.name], cwd=repo, check=True)
            staged = runner.snapshot(repo)
            self.assertNotEqual(before[1], staged[1])
            self.assertIn(b'\tfile\nname\0', staged[1])
            self.assertIn('index', runner.state_changes(before, staged))
            path.chmod(0o755)
            subprocess.run(['git', 'add', '--', path.name], cwd=repo, check=True)
            self.assertIn(b'100755 ', runner.snapshot(repo)[1])
            self.assertNotEqual(staged[1], runner.snapshot(repo)[1])

    def test_lossless_changes_and_final_message(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(['git', 'init', '-q', '-b', 'main'], cwd=repo, check=True)
            subprocess.run(['git', 'config', 'user.email', 'test@example.invalid'], cwd=repo, check=True)
            subprocess.run(['git', 'config', 'user.name', 'Test'], cwd=repo, check=True)
            (repo / 'file').write_bytes(b'before')
            subprocess.run(['git', 'add', '.'], cwd=repo, check=True)
            subprocess.run(['git', 'commit', '-qm', 'initial'], cwd=repo, check=True)
            before = runner.snapshot(repo)
            (repo / 'file').write_bytes(b'after')
            (repo / 'file').chmod(0o755)
            (repo / 'link').symlink_to('file')
            changes = runner.state_changes(before, runner.snapshot(repo))
            file_change = changes['paths']['file']
            self.assertEqual(base64.b64decode(file_change['before']['content_base64']), b'before')
            self.assertEqual(base64.b64decode(file_change['after']['content_base64']), b'after')
            self.assertNotEqual(file_change['before']['mode'], file_change['after']['mode'])
            self.assertEqual(changes['paths']['link']['after']['symlink_target'], 'file')
        self.assertEqual(runner.final_output('not json\n' + json.dumps({
            'type': 'message_end', 'message': {'role': 'assistant', 'content': [
                {'type': 'text', 'text': 'first'}, {'type': 'text', 'text': 'second'}]}})), 'first\nsecond')


if __name__ == '__main__':
    unittest.main()
