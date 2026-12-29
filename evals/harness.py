"""Shared execution and artifact helpers for skill evaluations."""
import json
import os
from pathlib import Path
import shlex
import signal
import subprocess


def execute(command, cwd, env, timeout):
    try:
        process = subprocess.Popen(command, cwd=cwd, env=env, text=True, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, start_new_session=(os.name == 'posix'))
        try:
            stdout, stderr = process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            if os.name == 'posix':
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            else:
                process.kill()
            stdout, stderr = process.communicate()
            return subprocess.CompletedProcess(command, 124, stdout, stderr + '\nCommand timed out.\n')
        return subprocess.CompletedProcess(command, process.returncode, stdout, stderr)
    except OSError as exc:
        return subprocess.CompletedProcess(command, 127, '', str(exc) + '\n')


def command_for(prompt, skill, model=None, command=None):
    if command:
        return shlex.split(command) + [prompt]
    return ['pi', '-p', '--mode', 'json', '--no-session', '--no-mcp', '--no-skills',
            '--no-prompt-templates', '--no-context-files', '--skill', str(skill),
            *(['--model', model] if model else []), '--', prompt]


def final_output(trace):
    final = []
    for line in trace.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(event, dict):
            continue
        message = event.get('message', {})
        if event.get('type') == 'message_end' and isinstance(message, dict) and message.get('role') == 'assistant':
            content = message.get('content', [])
            final = [part['text'] for part in content if isinstance(part, dict) and part.get('type') == 'text' and isinstance(part.get('text'), str)] if isinstance(content, list) else []
    return '\n'.join(final)


def write_artifacts(artifact, result, pi, metadata):
    (artifact / ('events.jsonl' if pi else 'stdout.txt')).write_text(result.stdout)
    (artifact / 'stderr.txt').write_text(result.stderr)
    (artifact / 'output.txt').write_text(final_output(result.stdout) if pi else result.stdout)
    (artifact / 'result.json').write_text(json.dumps(metadata, indent=2) + '\n')
