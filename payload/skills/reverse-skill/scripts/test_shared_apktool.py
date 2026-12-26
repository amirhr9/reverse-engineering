#!/usr/bin/env python3
"""Offline checks of shared-provider selection and native bootstrap delegation."""
import json
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    source = Path(subprocess.check_output([sys.executable, str(ROOT/'scripts/tool.py'), 'source'], text=True).strip())
    bridge = source/'skills/scripts/shared-apktool.py'
    checks = []
    with tempfile.TemporaryDirectory(prefix='shared-apktool-') as directory:
        temp = Path(directory)
        registry = temp/'registry with spaces'
        registry.mkdir()
        env = dict(os.environ, REVERSE_SKILLS_ROOT=str(registry), PYTHONDONTWRITEBYTECODE='1')

        def run(command, code=0, environment=env):
            result = subprocess.run(list(map(str, command)), env=environment, capture_output=True, text=True, timeout=60)
            assert result.returncode == code, (command, result.returncode, result.stdout, result.stderr)
            return result

        def provider(folder):
            skill = registry/folder
            (skill/'scripts').mkdir(parents=True)
            (skill/'SKILL.md').write_text('---\nname: apktool\ndescription: Offline protocol fixture\n---\n', encoding='utf-8')
            launcher = skill/'scripts/apktool.py'
            launcher.write_text('import json,sys\nprint(json.dumps(sys.argv[1:]))\nraise SystemExit(7 if sys.argv[1:]==["fail"] else 0)\n')
            return launcher

        missing = run([sys.executable, bridge, '--version'], 1)
        assert 'found 0' in missing.stderr
        checks.append('missing provider fails without legacy fallback')
        launcher = provider('renamed-service-folder')
        resolved = run([sys.executable, bridge, '--shared-resolve'])
        assert Path(resolved.stdout.strip()) == launcher
        checks.append('resolve by frontmatter across renamed folders and spaces')
        arguments = ['d', str(temp/'input with spaces.apk'), '-o', str(temp/'output with spaces'), '-p', str(temp/'frameworks')]
        result = run([sys.executable, bridge, *arguments])
        assert json.loads(result.stdout) == arguments
        checks.append('preserve argument boundaries and framework options')
        run([sys.executable, bridge, 'fail'], 7)
        checks.append('propagate provider failure exit code')
        second = provider('second-provider')
        duplicate = run([sys.executable, bridge, '--version'], 1)
        assert 'found 2' in duplicate.stderr
        checks.append('duplicate providers fail explicitly')
        second.unlink()
        (second.parent.parent/'SKILL.md').unlink()
        for relative in ['skills/scripts/bootstrap-reverse.sh', 'kali/scripts/bootstrap-reverse.sh']:
            result = run(['bash', source/relative, 'apktool', '--skip-refresh'])
            assert '["--version"]' in result.stdout, result.stdout
            checks.append(relative+': delegates restoration to provider')
        # A real launcher rejects a corrupt cache before downloading or execution.
        real_env = dict(os.environ, XDG_DATA_HOME=str(temp/'corrupt-cache'), PYTHONDONTWRITEBYTECODE='1')
        real_env.pop('REVERSE_SKILLS_ROOT', None)
        info = json.loads(run([sys.executable, bridge, '--shared-status'], environment=real_env).stdout)
        jar = Path(info['jar'])
        jar.parent.mkdir(parents=True)
        jar.write_bytes(b'corrupt offline fixture')
        info = json.loads(run([sys.executable, bridge, '--shared-status'], environment=real_env).stdout)
        assert not info['ready'] and not info['checksum_verified']
        checks.append('read-only discovery rejects corrupt cache')
        run([sys.executable, bridge, '--shared-probe'], 1, real_env)
        assert jar.read_bytes() == b'corrupt offline fixture'
        checks.append('read-only probe neither downloads nor replaces cache')
        if info['java']:
            result = run([sys.executable, bridge, '--version'], 1, real_env)
            assert 'checksum mismatch' in result.stderr
            checks.append('real provider refuses corrupt JAR through shared bridge')
        inventory = temp/'inventory.json'
        run(['bash', source/'skills/scripts/refresh-tool-index.sh', temp/'inventory.md', inventory], environment=real_env)
        row = next(row for row in json.loads(inventory.read_text(encoding='utf-8'))['tools'] if row['name'] == 'apktool')
        assert not row['available'] and row['source'] == 'shared-skill'
        assert jar.read_bytes() == b'corrupt offline fixture'
        checks.append('native inventory reports corrupt cache unavailable without restoring it')
        for relative in ['skills/scripts/bootstrap-reverse.sh', 'kali/scripts/bootstrap-reverse.sh',
                         'skills/scripts/refresh-tool-index.sh', 'kali/scripts/lib/tool-discovery.sh',
                         'skills/apk-reverse/scripts/decode.sh', 'skills/apk-reverse/scripts/rebuild-sign-install.sh']:
            run(['bash', '-n', source/relative])
            checks.append(relative+': shell syntax')
        # Run a copy whose module cache points at a new task-local directory.
        # This exercises real simultaneous archive extraction without touching live caches.
        module_code = 'import runpy,sys; launcher,cache=sys.argv[1:]; sys.argv=[launcher,"source"]; module=runpy.run_path(launcher); from pathlib import Path; module["source"].__globals__["CACHE"]=Path(cache); print(module["source"]())'
        command = [sys.executable, '-c', module_code, str(ROOT/'scripts/tool.py'), str(temp/'cold-cache')]
        with ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(lambda _: run(command, environment=dict(os.environ, PYTHONDONTWRITEBYTECODE='1')), range(6)))
        restored = [Path(result.stdout.strip().splitlines()[-1]) for result in results]
        assert len(set(restored)) == 1
        assert (restored[0]/'.restored').is_file()
        assert (restored[0]/'skills/scripts/shared-apktool.py').read_bytes() == bridge.read_bytes()
        checks.append('six concurrent cold-cache restorations produce one complete source')
        (restored[0]/'kali/scripts/bootstrap-reverse.sh').unlink()
        assert (restored[0]/'.restored').is_file()
        repaired = run(command, environment=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
        assert (Path(repaired.stdout.strip().splitlines()[-1])/'kali/scripts/bootstrap-reverse.sh').is_file()
        checks.append('repair partial source cache even when completion marker remains')
    print(json.dumps({'status': 'PASS', 'checks_passed': len(checks), 'checks': checks,
                      'device_test_performed': False, 'powershell_executed': False}, indent=2))


if __name__ == '__main__':
    main()
