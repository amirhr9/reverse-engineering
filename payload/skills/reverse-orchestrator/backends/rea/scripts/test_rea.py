#!/usr/bin/env python3
"""Exercise the actual pinned CLI and case adapter using a synthetic local APK.

No application execution, cloud devices, credentials or native analysis engines.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

BACKEND = Path(__file__).resolve().parents[1]
REA = BACKEND / 'scripts/rea.py'
ORCH = BACKEND.parents[1] / 'scripts/orchestrate.py'


def main():
    checks = []

    def run(script, *args, code=0, env=None):
        p = subprocess.run([sys.executable, str(script), *map(str, args)],
                           capture_output=True, text=True, timeout=90, env=env)
        assert p.returncode == code, (args, p.returncode, p.stdout[-2000:], p.stderr[-2000:])
        return json.loads(p.stdout if code == 0 else p.stderr)

    health = run(REA, 'doctor')
    assert health['runtime_ready'] and health['jadx_cached_verified']
    assert health['android_analysis_ready'] == (
        health['runtime_ready'] and health['jadx_cached_verified'] and
        health['jdk_compiler_ready'] and health['owned_subprocess_ready'])
    checks.append('actual runtime and separated provider readiness')
    with tempfile.TemporaryDirectory(prefix='rea-case-check-') as tmp:
        root = Path(tmp)
        sample = root / 'fixture with spaces.apk'
        with zipfile.ZipFile(sample, 'w') as z:
            z.writestr('assets/probe.txt', 'Synthetic archive; no executable target code')
        result = run(ORCH, 'init', '--project', root, '--sample', sample,
                     '--hint', 'offline Android archive inventory', '--name', 'rea-fixture')
        case = Path(result['case'])
        run(ORCH, 'route', '--case', case)
        result = run(ORCH, 'rea', '--case', case, '--', 'identify-flutter-build', '@input', '--format', 'json')
        assert result['status'] == 'passed'
        state = run(ORCH, 'status', '--case', case)
        first = state['steps']['rea-analysis']['attempts'][0]
        produced = json.loads((case / first['stdout']).read_text(encoding='utf-8'))
        assert produced and first['returncode'] == 0 and first['evidence_ids']
        checks.append('real REA query through case with retained canonical output')
        run(ORCH, 'rea', '--case', case, '--', 'identify-flutter-build', '@input', '--format', 'json')
        state = run(ORCH, 'status', '--case', case)
        assert len(state['steps']['rea-analysis']['attempts']) == 2
        checks.append('repeated queries preserve separate attempts')
        run(ORCH, 'rea', '--case', case, '--', 'identify-flutter-build', str(root / 'absent.apk'), '--format', 'json', code=1)
        state = run(ORCH, 'status', '--case', case)
        assert state['steps']['rea-analysis']['status'] == 'failed'
        assert state['steps']['rea-analysis']['attempts'][-1]['returncode'] != 0
        assert first['returncode'] == 0
        checks.append('failed query is retained and cannot become a pass')
        run(ORCH, 'rea', '--case', case, '--', 'identify-flutter-build', '@input', '--format', 'json')
        state = run(ORCH, 'status', '--case', case)
        assert len(state['steps']['rea-analysis']['attempts']) == 4
        assert state['steps']['rea-analysis']['status'] == 'passed'
        run(ORCH, 'verify', '--case', case)
        checks.append('retry and evidence integrity')
        run(ORCH, 'report', '--case', case)
        summary = json.loads((case / 'report/summary.json').read_text(encoding='utf-8'))
        assert [a['status'] for a in summary['rea_attempts']] == ['passed', 'passed', 'failed', 'passed']
        assert all(a['operation'] == 'identify-flutter-build' for a in summary['rea_attempts'])
        assert '| 3 | identify-flutter-build | operation | failed |' in (case / 'report/report.md').read_text(encoding='utf-8')
        checks.append('later success cannot hide an earlier REA failure in the report')
        copied = case / state['input']['path']
        copied.chmod(0o600)
        original = copied.read_bytes()
        copied.write_bytes(b'tampered')
        run(ORCH, 'rea', '--case', case, '--', 'identify-flutter-build', '@input', code=1)
        after = run(ORCH, 'status', '--case', case)
        assert len(after['steps']['rea-analysis']['attempts']) == 4
        copied.write_bytes(original)
        copied.chmod(0o400)
        checks.append('tampered input rejected before a new specialist attempt')
        selected = os.environ.copy()
        selected['REA_JADX_MCP_JAR'] = str(root / 'missing.jar')
        unavailable = run(REA, 'doctor', env=selected)
        assert unavailable['runtime_ready'] and not unavailable['android_analysis_ready']
        assert not unavailable['jadx_cached_verified']
        checks.append('missing explicitly selected JADX is not masked by default cache')
        bad = root / 'bad.jar'
        bad.write_bytes(b'not the pinned release')
        selected['REA_JADX_MCP_JAR'] = str(bad)
        run(REA, 'run', '--', '--version', code=1, env=selected)
        checks.append('corrupt explicitly selected JADX fails checksum validation')
    print(json.dumps({'status': 'passed', 'checks': checks,
                      'device_test_performed': False,
                      'owned_subprocess_ready': health['owned_subprocess_ready']}, indent=2))


if __name__ == '__main__':
    main()
