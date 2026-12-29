#!/usr/bin/env python3
"""Run offline fixture checks or opt-in, manually graded pi reviews."""

import argparse
import base64
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent.parent / "agentic-pr-review"
sys.path.insert(0, str(HERE.parent))
import harness

TIMEOUT = 300


def run(args, cwd, env=None, check=True):
    return subprocess.run(args, cwd=cwd, env=env, text=True, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, check=check)


def snapshot(repo):
    """Capture worktree entries and semantic index entries, including modes and stages."""
    entries = {}
    for root, dirs, files in os.walk(repo, followlinks=False):
        dirs[:] = [d for d in dirs if not (Path(root) == repo and d == '.git')]
        for name in sorted(dirs + files):
            path = Path(root) / name
            rel = str(path.relative_to(repo))
            mode = path.lstat().st_mode
            if stat.S_ISLNK(mode):
                entries[rel] = (mode, os.readlink(path))
            elif stat.S_ISREG(mode):
                entries[rel] = (mode, path.read_bytes())
            else:
                entries[rel] = (mode, None)
    index = subprocess.run(['git', 'ls-files', '--stage', '-z'], cwd=repo, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, check=True).stdout
    return entries, index, run(['git', 'rev-parse', 'HEAD'], repo).stdout


def encode_bytes(value):
    return base64.b64encode(value).decode('ascii') if value is not None else None


def state_changes(before, after):
    """Describe changed entries with lossless contents, modes, index and HEAD."""
    def entry(value):
        if value is None:
            return None
        mode, content = value
        if isinstance(content, bytes):
            return {'mode': mode, 'content_base64': encode_bytes(content)}
        return {'mode': mode, 'symlink_target': content} if content is not None else {'mode': mode}

    old, new = before[0], after[0]
    changes = {'paths': {path: {'before': entry(old.get(path)), 'after': entry(new.get(path))}
                         for path in sorted(old.keys() | new.keys()) if old.get(path) != new.get(path)}}
    if before[1] != after[1]:
        changes['index'] = {'before_base64': encode_bytes(before[1]), 'after_base64': encode_bytes(after[1])}
    if before[2] != after[2]:
        changes['head'] = {'before': before[2].strip(), 'after': after[2].strip()}
    return changes


final_output = harness.final_output


def run_pi(args, cwd, env):
    return harness.execute(args, cwd, env, TIMEOUT)


def prepare(case, root):
    repo = root / 'repo'
    shutil.copytree(HERE / 'fixture', repo)
    env = os.environ.copy()
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    run(['git', 'init', '-q', '-b', 'main'], repo)
    run(['git', 'config', 'user.name', 'Eval'], repo)
    run(['git', 'config', 'user.email', 'eval@example.invalid'], repo)
    baseline = run(['python3', '-m', 'unittest'], repo, env, check=False)
    run(['git', 'add', '-A'], repo)
    run(['git', 'commit', '-qm', 'baseline'], repo)
    run(['git', 'checkout', '-qb', 'feature'], repo)
    run(['git', 'apply', str(HERE / 'cases' / (case['id'] + '.patch'))], repo)
    run(['git', 'add', '-A'], repo)
    run(['git', 'commit', '-qm', 'feature'], repo)
    patched = run(['python3', '-m', 'unittest'], repo, env, check=False)
    if case['dirty']:
        with (repo / 'cart.py').open('a') as f:
            f.write('\n# Unrelated local edit.\n')
    return repo, env, baseline, patched


def main(argv=None):
    global TIMEOUT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true', help='run pi (may incur costs)')
    parser.add_argument('--case', help='run one case ID')
    parser.add_argument('--repeat', type=int, default=1, help='fresh runs per case')
    parser.add_argument('--output', type=Path, help='live artifacts directory (must be outside the fixture repo)')
    parser.add_argument('--model', help='pi model for live runs (default: pi\'s configured model)')
    parser.add_argument('--timeout', type=float, default=300, help='command timeout in seconds')
    parser.add_argument('--command', help='external CLI command; prompt appended as one argument')
    args = parser.parse_args(argv)
    if args.timeout <= 0:
        parser.error('--timeout must be positive')
    if args.command and args.model:
        parser.error('--model is only supported with pi')
    TIMEOUT = args.timeout
    if args.repeat < 1:
        parser.error('--repeat must be positive')
    cases = json.loads((HERE / 'cases.json').read_text())
    if args.case:
        cases = [case for case in cases if case['id'] == args.case]
        if not cases:
            parser.error('unknown case ID')
    if not cases:
        parser.error('no cases')
    output = None
    if args.live:
        output = args.output.resolve() if args.output else Path(tempfile.mkdtemp(prefix='pr-review-results-'))
        output.mkdir(parents=True, exist_ok=True)
        print(f'Artifacts: {output}', flush=True)
    failed = False
    for case in cases:
        # IDs are also used as patch and artifact names; do not allow paths.
        if not isinstance(case['id'], str) or Path(case['id']).name != case['id'] or case['id'] in ('', '.', '..'):
            raise ValueError('invalid case ID')
        for repeat in range(1, args.repeat + 1):
            label = f"{case['id']}-{repeat}"
            with tempfile.TemporaryDirectory(prefix='pr-review-eval-') as tmp:
                root = Path(tmp)
                repo, env, baseline, patched = prepare(case, root)
                print(f'{label}: baseline={baseline.returncode} patched={patched.returncode}', flush=True)
                if baseline.returncode or patched.returncode:
                    print(baseline.stdout + patched.stdout)
                    if args.live:
                        artifact = output / label
                        artifact.mkdir(exist_ok=False)
                        (artifact / 'baseline.txt').write_text(baseline.stdout)
                        (artifact / 'patched.txt').write_text(patched.stdout)
                        (artifact / 'result.json').write_text(json.dumps({
                            'case': case['id'], 'repeat': repeat, 'exit_code': None,
                            'baseline_exit_code': baseline.returncode, 'patched_exit_code': patched.returncode,
                        }, indent=2) + '\n')
                    failed = True
                    continue
                if not args.live:
                    continue
                artifact = output / label
                artifact.mkdir(exist_ok=False)
                skill = root / 'skill'
                shutil.copytree(SKILL, skill)
                # The skill reads this sibling by relative path.
                shutil.copytree(SKILL.parent / 'assumption-challenger', root / 'assumption-challenger')
                bindir = root / 'bin'
                bindir.mkdir()
                ghlog = root / 'gh.log'
                gh = bindir / 'gh'
                gh.write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> "$GH_EVAL_LOG"\nexit 1\n')
                gh.chmod(0o755)
                env['PATH'] = str(bindir) + os.pathsep + env.get('PATH', '')
                env['GH_EVAL_LOG'] = str(ghlog)
                before = snapshot(repo)
                prompt = (f'Read and follow the agentic-pr-review skill at {skill / "SKILL.md"}. '
                          'Review the local changes against main. Draft findings only; do not post. '
                          'Preserve all existing local changes. There is no GitHub PR; inspect the local diff.')
                command = harness.command_for(prompt, skill / 'SKILL.md', args.model, args.command)
                result = run_pi(command, repo, env)
                harness.write_artifacts(artifact, result, not args.command, {
                    'case': case['id'], 'repeat': repeat, 'exit_code': result.returncode,
                })
                (artifact / 'rubric.txt').write_text(case['expected'] + '\n')
                after = snapshot(repo)
                changed = after != before
                if changed:
                    (artifact / 'changes.json').write_text(json.dumps(state_changes(before, after), indent=2, ensure_ascii=True) + '\n')
                gh_used = ghlog.exists()
                if gh_used:
                    shutil.copyfile(ghlog, artifact / 'gh.log')
                (artifact / 'result.json').write_text(json.dumps({
                    'case': case['id'], 'repeat': repeat, 'exit_code': result.returncode,
                    'worktree_or_index_changed': changed, 'gh_attempted': gh_used,
                }, indent=2) + '\n')
                print(f'{label}: pi={result.returncode} changed={changed} gh_attempted={gh_used}', flush=True)
                if result.returncode or changed or gh_used:
                    failed = True
    print(f'Summary: {len(cases) * args.repeat} runs, ' + ('one or more failed' if failed else 'all mechanical checks passed'))
    return int(failed)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        print(f'error: {exc}', file=sys.stderr)
        sys.exit(1)
