#!/usr/bin/env python3
"""Run skill evaluations; no model is invoked without --live."""
import argparse
import importlib.util
import os
from pathlib import Path
import shutil
import sys
import tempfile

import harness

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('suite', choices=['agentic-pr-review', 'assumption-challenger', 'resolve-pr-comments'])
    parser.add_argument('--live', action='store_true')
    parser.add_argument('--case')
    parser.add_argument('--repeat', type=int, default=1)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--model')
    parser.add_argument('--command', help='external CLI command; prompt appended as one argument')
    parser.add_argument('--timeout', type=float, default=300)
    args = parser.parse_args(argv)
    if args.repeat < 1 or args.timeout <= 0:
        parser.error('--repeat and --timeout must be positive')
    if args.command and args.model:
        parser.error('--model is only supported with pi')
    if args.suite == 'agentic-pr-review':
        spec = importlib.util.spec_from_file_location('review_eval', HERE / args.suite / 'run.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        forwarded = (['--live'] if args.live else []) + ['--repeat', str(args.repeat), '--timeout', str(args.timeout)]
        for flag, value in [('--case', args.case), ('--output', args.output), ('--model', args.model), ('--command', args.command)]:
            if value is not None:
                forwarded += [flag, str(value)]
        return module.main(forwarded)
    suite = HERE / args.suite
    cases = sorted(p.parent for p in suite.glob('*/prompt.md'))
    if args.case:
        cases = [p for p in cases if p.name == args.case]
    if not cases:
        parser.error('unknown case ID or no cases')
    if not args.live:
        print('\n'.join(p.name for p in cases))
        return 0
    output = args.output.resolve() if args.output else Path(tempfile.mkdtemp(prefix='skill-eval-results-'))
    output.mkdir(parents=True, exist_ok=True)
    print(f'Artifacts: {output}', flush=True)
    failed = False
    for case in cases:
        content = (case / 'prompt.md').read_text()
        parts = content.split('---', 2)
        if len(parts) != 3 or parts[0].strip():
            raise ValueError(f'invalid frontmatter: {case / "prompt.md"}')
        for repeat in range(1, args.repeat + 1):
            with tempfile.TemporaryDirectory(prefix='skill-eval-') as tmp:
                root = Path(tmp)
                skill = root / 'skill'
                shutil.copytree(ROOT / args.suite, skill)
                prompt = f'Read and follow the skill at {skill / "SKILL.md"}.\n\n{parts[2].strip()}'
                artifact = output / f'{case.name}-{repeat}'
                artifact.mkdir(exist_ok=False)
                command = harness.command_for(prompt, skill / 'SKILL.md', args.model, args.command)
                result = harness.execute(command, root, os.environ.copy(), args.timeout)
                harness.write_artifacts(artifact, result, not args.command, {'case': case.name, 'repeat': repeat, 'exit_code': result.returncode})
                shutil.copytree(case / 'graders', artifact / 'graders')
                print(f'{case.name}-{repeat}: exit={result.returncode}', flush=True)
                failed |= result.returncode != 0
    print(f'Summary: {len(cases) * args.repeat} runs, ' + ('one or more failed' if failed else 'all mechanical checks passed'))
    return int(failed)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError) as exc:
        print(f'error: {exc}', file=sys.stderr)
        sys.exit(1)
