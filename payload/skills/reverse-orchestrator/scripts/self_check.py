#!/usr/bin/env python3
"""Offline regression checks for the case protocol; no device, secrets or sample execution."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

CLI = Path(__file__).with_name('orchestrate.py')


def check():
    count = 0
    with tempfile.TemporaryDirectory(prefix='reverse-orchestrator-check-') as tmp:
        root = Path(tmp)
        sample = root / 'sample with spaces.js'
        sample.write_text('export const answer = 42;\n', encoding='utf-8')
        def run(*args, code=0):
            nonlocal count
            p = subprocess.run([sys.executable, str(CLI), *map(str, args)], capture_output=True, text=True, timeout=90)
            assert p.returncode == code, (args, p.returncode, p.stdout, p.stderr)
            count += 1
            return json.loads(p.stdout or p.stderr)
        made = run('init', '--project', root, '--sample', sample, '--hint', 'javascript local source analysis', '--name', 'source-case')
        case = Path(made['case'])
        run('init', '--project', root, '--sample', sample, '--hint', 'source', '--name', 'source-case', code=1)
        run('route', '--case', case)
        run('triage', '--case', case)
        run('catalog', '--case', case, '--query', 'مهندسی معکوس')
        run('catalog', '--case', case, '--query', 'android')
        run('exec', '--case', case, '--', sys.executable, '-c', 'print("observation one")')
        run('exec', '--case', case, '--', sys.executable, '-c', 'print("observation two")')
        run('exec', '--case', case, '--', sys.executable, '-c', 'print("observation three")')
        run('exec', '--case', case, '--', sys.executable, '-c', 'print("observation four")')
        state = run('status', '--case', case)
        assert len(state['steps']['analysis']['attempts']) == 4
        assert len(state['steps']['catalog']['attempts']) == 2
        run('exec', '--case', case, '--step', '../escape', '--', sys.executable, '-c', 'print(1)', code=1)
        run('exec', '--case', case, '--step', 'negative', '--', sys.executable, '-c', 'raise SystemExit(7)', code=1)
        state = run('status', '--case', case)
        assert state['steps']['negative']['status'] == 'failed'
        assert state['steps']['negative']['attempts'][0]['returncode'] == 7
        run('exec', '--case', case, '--step', 'negative', '--', sys.executable, '-c', 'print("recovered")')
        run('exec', '--case', case, '--step', 'timeout', '--timeout', '1', '--', sys.executable, '-c', 'import time; time.sleep(3)', code=1)
        run('skip', '--case', case, '--step', 'timeout', '--reason', 'Intentional bounded timeout check')
        state = run('status', '--case', case)
        eid = state['evidence'][0]['id']
        run('finding', '--case', case, '--title', 'local source sample', '--location', 'input',
            '--explanation', 'Source contains a constant', '--evidence', eid)
        run('finding', '--case', case, '--title', 'unconfirmed', '--location', 'input',
            '--explanation', 'One observation', '--evidence', eid, '--status', 'validated', '--validation', 'One file only', code=1)
        run('report', '--case', case)
        review = run('review', '--case', case)
        assert review['status'] == 'passed'
        run('verify', '--case', case)
        # Missing/changed evidence must prevent a clean report.
        snapshot = case / state['evidence'][0]['path']
        old = snapshot.read_bytes()
        snapshot.chmod(0o600)
        snapshot.write_bytes(b'changed')
        bad = run('verify', '--case', case, code=1)
        assert bad['errors']
        run('report', '--case', case, code=1)
        snapshot.write_bytes(old)
        snapshot.chmod(0o400)
        run('verify', '--case', case)
        run('reset', '--case', case, '--step', 'analysis', '--reason', 'Continue investigation')
        state_path = case / 'state.json'
        state = json.loads(state_path.read_text(encoding='utf-8'))
        state['steps']['analysis']['status'] = 'running'
        state_path.write_text(json.dumps(state))
        resumed = run('status', '--case', case)
        assert resumed['steps']['analysis']['status'] == 'interrupted'
        assert len(resumed['steps']['analysis']['attempts']) == 4
        run('next', '--case', case)
        orphan = case / 'runs/analysis-005'
        orphan.mkdir()
        (orphan / 'stdout.txt').write_text('Interrupted but preserved output\n', encoding='utf-8')
        (orphan / 'stderr.txt').write_text('', encoding='utf-8')
        restored = run('status', '--case', case)
        assert len(restored['steps']['analysis']['attempts']) == 5
        assert restored['steps']['analysis']['status'] == 'interrupted'
        run('exec', '--case', case, '--', sys.executable, '-c', 'print("after recovery")')
        assert (case / 'runs/analysis-006/command.json').is_file()
        run('init', '--project', root, '--url', 'https://example.invalid/app', '--hint', 'web endpoint', '--name', 'url-case')
        url_case = root / 'work/url-case'
        run('route', '--case', url_case)
        run('triage', '--case', url_case)
        run('decode', '--case', url_case, code=1)
        marker = url_case / 'should-not-run.txt'
        command = [sys.executable, '-c', 'from pathlib import Path; Path("should-not-run.txt").write_text("executed", encoding="utf-8")']
        for step in ('analysis', 'route', 'catalog', 'review'):
            run('exec', '--case', url_case, '--step', step, '--', *command, code=1)
            assert not marker.exists(), 'A step name bypassed the target scope guard'
        scope = url_case / 'scope.md'
        original_scope = scope.read_text(encoding='utf-8')
        scope.write_text(original_scope + '\n## auth\n- status: granted\n', encoding='utf-8')
        run('exec', '--case', url_case, '--step', 'allowed', '--', sys.executable, '-c', 'print("authorized fixture")')
        run('route', '--case', url_case)
        assert '- status: granted' in scope.read_text(encoding='utf-8')
        scope.write_text(original_scope + '\n## auth\n- status: revoked\n', encoding='utf-8')
        run('exec', '--case', url_case, '--step', 'allowed', '--', *command, code=1)
        assert not marker.exists(), 'A retry bypassed revoked scope'
        run('route', '--case', url_case)  # An already recorded route is metadata only.
        assert '- status: revoked' in scope.read_text(encoding='utf-8')
        scope.write_text(original_scope, encoding='utf-8')

        # A container with nested APKs is a split set, not a standalone APK.
        import zipfile
        container = root / 'app.apks'
        with zipfile.ZipFile(container, 'w') as z:
            z.writestr('base.apk', b'not executed')
            z.writestr('split_config.apk', b'not executed')
        split = run('init', '--project', root, '--sample', container, '--hint', 'Android splits', '--name', 'split-case')
        assert split['input']['kind'] == 'android-splits'
        run('smoke', '--case', split['case'], code=1)
    return {'status': 'passed', 'checks': count, 'device_test_performed': False,
            'coverage': ['case lifecycle', 'real adapters and strict review', 'repeat commands', 'failure/retry',
                         'timeout', 'resume', 'evidence tamper', 'finding evidence', 'URL inputs', 'split guard', 'network execution authorization', 'reserved-step scope enforcement', 'revoked retry rejection']}


if __name__ == '__main__':
    print(json.dumps(check(), indent=2))
