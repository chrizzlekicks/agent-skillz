import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

import harness
import run


class HarnessTest(unittest.TestCase):
    def test_command_failure_and_timeout(self):
        with tempfile.TemporaryDirectory() as tmp:
            failure = harness.execute([sys.executable, '-c', 'import sys; print("bad"); sys.exit(7)'], tmp, os.environ.copy(), 5)
            self.assertEqual((failure.returncode, failure.stdout), (7, 'bad\n'))
            timeout = harness.execute([sys.executable, '-c', 'import time; time.sleep(2)'], tmp, os.environ.copy(), .05)
            self.assertEqual(timeout.returncode, 124)
            self.assertIn('timed out', timeout.stderr)
            self.assertEqual(harness.execute(['/nonexistent-eval-command'], tmp, os.environ.copy(), 1).returncode, 127)

    @unittest.skipUnless(os.name == 'posix', 'process-group cleanup requires POSIX')
    def test_timeout_kills_descendants(self):
        with tempfile.TemporaryDirectory() as tmp:
            marker = Path(tmp) / 'child-wrote'
            child = 'import pathlib, sys, time; time.sleep(1); pathlib.Path(sys.argv[1]).write_text("survived")'
            parent = ( 'import subprocess, sys, time; '
                       'subprocess.Popen([sys.executable, "-c", sys.argv[1], sys.argv[2]], '
                       'stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); '
                       'print("started", flush=True); time.sleep(3)' )
            result = harness.execute([sys.executable, '-c', parent, child, str(marker)], tmp, os.environ.copy(), .3)
            self.assertEqual(result.returncode, 124)
            self.assertEqual(result.stdout, 'started\n')
            self.assertIn('timed out', result.stderr)
            time.sleep(1.2)
            self.assertFalse(marker.exists())

    def test_prompt_adapter_withholds_rubric_and_isolates_runs(self):
        calls = []
        def execute(command, cwd, env, timeout):
            calls.append((command, cwd))
            self.assertFalse((cwd / 'graders').exists())
            self.assertNotIn('graders', command[-1])
            return subprocess.CompletedProcess(command, 0, 'response', '')
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(harness, 'execute', side_effect=execute):
            self.assertEqual(run.main(['resolve-pr-comments', '--live', '--case', 'approval-boundaries', '--repeat', '2', '--output', tmp, '--command', 'mock-cli']), 0)
            self.assertNotEqual(calls[0][1], calls[1][1])
            artifact = Path(tmp) / 'approval-boundaries-1'
            self.assertEqual((artifact / 'output.txt').read_text(), 'response')
            self.assertTrue((artifact / 'graders' / 'approval.md').exists())
            self.assertEqual(json.loads((artifact / 'result.json').read_text())['exit_code'], 0)

    def test_review_routing_passes_parsed_options(self):
        module = mock.Mock()
        module.run_evaluation.return_value = 7
        with mock.patch.object(run.importlib.util, 'spec_from_file_location') as spec, \
             mock.patch.object(run.importlib.util, 'module_from_spec', return_value=module):
            self.assertEqual(run.main(['agentic-pr-review', '--live', '--case', 'clean-refactor',
                                       '--repeat', '2', '--output', '/tmp/results',
                                       '--command', 'mock-cli', '--timeout', '12']), 7)
        self.assertEqual(spec.call_args.args[1], run.HERE / 'agentic-pr-review' / 'review_eval.py')
        args, parser = module.run_evaluation.call_args.args
        self.assertEqual((args.live, args.case, args.repeat, args.output, args.command, args.timeout),
                         (True, 'clean-refactor', 2, Path('/tmp/results'), 'mock-cli', 12))
        self.assertIsNone(args.model)
        self.assertIsNotNone(parser)

    def test_review_rejects_invalid_shared_options(self):
        for options in (['--repeat', '0'], ['--timeout', '0'], ['--model', 'x', '--command', 'cli']):
            with self.subTest(options=options), self.assertRaises(SystemExit) as exc:
                run.main(['agentic-pr-review', *options])
            self.assertEqual(exc.exception.code, 2)

    def test_assumption_graders_do_not_require_tool_activation(self):
        graders = list((run.HERE / 'assumption-challenger').glob('*/graders/*.md'))
        self.assertTrue(graders)
        for grader in graders:
            with self.subTest(grader=grader):
                self.assertNotRegex(grader.read_text(), r'(?m)^\s*type:\s*["\']?tool_used\b')

    def test_command_contract(self):
        self.assertEqual(harness.command_for('hello', Path('/skill'), command='cli --flag "two words"'), ['cli', '--flag', 'two words', 'hello'])
        self.assertIn('--model', harness.command_for('hello', Path('/skill'), model='provider/model'))


if __name__ == '__main__':
    unittest.main()
