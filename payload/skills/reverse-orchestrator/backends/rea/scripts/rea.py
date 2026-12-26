#!/usr/bin/env python3
"""Restore and run a pinned REA release without changing agent configuration."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
PIN = json.loads((ROOT / 'references/release.json').read_text(encoding='utf-8'))
BASE = Path(os.environ.get('REA_DATA_ROOT') or
            Path(os.environ.get('XDG_DATA_HOME') or Path.home() / '.local/share') / 'rea-work').resolve()
CACHE = BASE / PIN['version']
ENTRY = CACHE / 'node_modules/rea-agents/scripts/rea.mjs'
JAR = BASE / 'engines' / f"jadx-headless-mcp-{PIN['jadx']['version']}-all.jar"


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def checked_archive(download=False):
    candidates = [ROOT / 'assets' / PIN['archive'], BASE / 'archives' / PIN['archive'],
                  CACHE / PIN['archive']]
    path = next((p for p in candidates if p.is_file()), None)
    if path is None and download:
        path = candidates[1]
        path.parent.mkdir(parents=True, exist_ok=True)
        staged = None
        try:
            with tempfile.NamedTemporaryFile(dir=path.parent, suffix='.part', delete=False) as out:
                staged = Path(out.name)
                request = urllib.request.Request(PIN['archive_url'], headers={'User-Agent': 'REA-Work-Adapter'})
                with urllib.request.urlopen(request, timeout=60) as response:
                    shutil.copyfileobj(response, out)
            verify_archive(staged)
            staged.replace(path)
        finally:
            if staged:
                staged.unlink(missing_ok=True)
    if path is None:
        raise RuntimeError('Pinned REA archive is not cached; run install to restore it')
    verify_archive(path)
    return path


def verify_archive(path):
    if sha(path) != PIN['sha256']:
        raise RuntimeError('REA archive failed SHA-256 verification')
    digest = hashlib.sha512(path.read_bytes()).digest()
    if 'sha512-' + base64.b64encode(digest).decode() != PIN['integrity']:
        raise RuntimeError('REA archive failed npm integrity verification')


def node_path():
    node = shutil.which('node')
    if not node:
        raise RuntimeError('Node.js is missing; use a supported Node 22, 24 or >=26 runtime')
    version = subprocess.check_output([node, '--version'], text=True, timeout=10).strip()
    parts = tuple(map(int, version.lstrip('v').split('.')))
    if not ((parts[0] == 22 and parts >= (22, 19, 0)) or
            (parts[0] == 24 and parts >= (24, 11, 0)) or parts[0] >= 26):
        raise RuntimeError(f'Unsupported Node version: {version}')
    return node


def runtime_present():
    marker = CACHE / 'installed.json'
    if not ENTRY.is_file() or not marker.is_file():
        return False
    try:
        data = json.loads(marker.read_text(encoding='utf-8'))
        return (data['archive_sha256'] == PIN['sha256'] and
                data['lock_sha256'] == sha(ROOT / 'assets/package-lock.json') and
                data['entry_sha256'] == sha(ENTRY))
    except (OSError, ValueError, KeyError):
        return False


def environment():
    env = os.environ.copy()
    selected = Path(env.get('REA_JADX_MCP_JAR', str(JAR)))
    if selected.is_file():
        if sha(selected) != PIN['jadx']['sha256']:
            raise RuntimeError('Cached JADX failed checksum verification; refusing execution')
        env['REA_JADX_MCP_JAR'] = str(selected.resolve())
    # Preserve explicit caller selection; choose the existing system Java otherwise.
    if 'JAVA_HOME' not in env and shutil.which('java'):
        java = Path(shutil.which('java')).resolve()
        env['JAVA_HOME'] = str(java.parent.parent)
    return env


def install_android():
    node_path()
    env = environment()
    java_name = 'bin/java.exe' if os.name == 'nt' else 'bin/java'
    java = Path(env['JAVA_HOME']) / java_name if env.get('JAVA_HOME') else (Path(shutil.which('java')) if shutil.which('java') else None)
    if not java or not java.is_file():
        raise RuntimeError('JADX requires an existing full JDK; set JAVA_HOME')
    probe = subprocess.run([str(java), '--list-modules'], capture_output=True,
                           text=True, timeout=15, check=True)
    if not any(line.startswith('jdk.compiler@') for line in probe.stdout.splitlines()):
        raise RuntimeError('Selected Java has no jdk.compiler module; select a full JDK')
    if JAR.exists():
        if sha(JAR) != PIN['jadx']['sha256']:
            raise RuntimeError('Cached JADX checksum mismatch; preserve and investigate it')
        return
    JAR.parent.mkdir(parents=True, exist_ok=True)
    staged = None
    try:
        with tempfile.NamedTemporaryFile(dir=JAR.parent, suffix='.part', delete=False) as out:
            staged = Path(out.name)
            request = urllib.request.Request(PIN['jadx']['url'], headers={'User-Agent': 'REA-Work-Adapter'})
            with urllib.request.urlopen(request, timeout=60) as response:
                shutil.copyfileobj(response, out)
        if sha(staged) != PIN['jadx']['sha256']:
            raise RuntimeError('Downloaded JADX failed release checksum verification')
        staged.replace(JAR)
    finally:
        if staged:
            staged.unlink(missing_ok=True)


def install(android=False):
    node = node_path()
    BASE.mkdir(parents=True, exist_ok=True)
    with (BASE / '.install.lock').open('a') as lock:
        if os.name == 'posix':
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX)
        elif os.name == 'nt':
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        archive = checked_archive(download=True)
        if not runtime_present():
            npm = shutil.which('npm')
            if not npm:
                raise RuntimeError('npm is required to restore the pinned runtime')
            CACHE.mkdir(parents=True, exist_ok=True)
            for name in ('package.json', 'package-lock.json'):
                shutil.copy2(ROOT / 'assets' / name, CACHE / name)
            if archive.resolve() != (CACHE / PIN['archive']).resolve():
                shutil.copy2(archive, CACHE / PIN['archive'])
            subprocess.run([npm, 'ci', '--omit=dev', '--omit=optional', '--ignore-scripts',
                            '--no-audit', '--no-fund'], cwd=CACHE,
                           stdout=sys.stderr, stderr=sys.stderr, timeout=600, check=True)
            version = subprocess.check_output([node, str(ENTRY), '--version'], text=True, timeout=30).strip()
            if version != PIN['version']:
                raise RuntimeError(f'Unexpected installed REA version: {version}')
            marker = {'version': version, 'archive_sha256': PIN['sha256'],
                      'lock_sha256': sha(ROOT / 'assets/package-lock.json'), 'entry_sha256': sha(ENTRY)}
            (CACHE / 'installed.json').write_text(json.dumps(marker, indent=2) + '\n')
        if android:
            install_android()
    return doctor()


def process_readiness(node):
    """Probe from Node, the actual REA host; never emulate ps or weaken ownership."""
    if os.name == 'nt':
        script = r'''
const { execFile } = require('node:child_process');
execFile('tasklist', ['/FI', 'PID eq ' + process.pid, '/FO', 'CSV', '/NH'],
  {timeout: 5000}, (error, stdout, stderr) => {
    const visible = !error && stdout.includes(String(process.pid));
    console.log(JSON.stringify({ready: visible, detail: visible
      ? 'Node process is visible in the Windows tasklist table'
      : 'Cannot verify Node process via tasklist: ' + (stderr || error?.message || '')}));
  });
'''
        try:
            probe = subprocess.run([node, '-e', script], capture_output=True, text=True, timeout=10)
            result = json.loads(probe.stdout)
            return probe.returncode == 0 and result.get('ready') is True, result['detail']
        except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
            return False, 'Cannot verify Node process ownership: ' + str(exc)[:1200]
    if not sys.platform.startswith('linux'):
        return False, 'Owned subprocess readiness has not been verified on this host'
    script = r'''
const { execFile } = require('node:child_process');
execFile('ps', ['-axo', 'pid=,ppid=,pgid=,uid=,stat=,command='],
  {timeout: 5000, maxBuffer: 4 * 1024 * 1024}, (error, stdout, stderr) => {
    const visible = !error && stdout.split('\n').some(line =>
      Number(line.trim().split(/\s+/)[0]) === process.pid);
    console.log(JSON.stringify({ready: visible, detail: visible
      ? 'Node process is visible in the real procps process table; operation-specific ownership remains checked by REA'
      : 'REA Node process cannot establish process ownership: ' +
        (stderr.trim() || error?.message || 'its PID is absent from ps').slice(0, 1200)}));
  });
'''
    try:
        probe = subprocess.run([node, '-e', script], capture_output=True, text=True, timeout=10)
        result = json.loads(probe.stdout)
        return probe.returncode == 0 and result.get('ready') is True, result['detail']
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        return False, 'Cannot verify Node process ownership: ' + str(exc)[:1200]


def doctor():
    node = node_path()
    archive_cached = any(p.is_file() for p in [ROOT / 'assets' / PIN['archive'],
                         BASE / 'archives' / PIN['archive'], CACHE / PIN['archive']])
    if archive_cached:
        checked_archive()
    installed = runtime_present()
    version = None
    if installed:
        version = subprocess.check_output([node, str(ENTRY), '--version'], text=True,
                                          timeout=30, env=environment()).strip()
    process_ready, process_detail = process_readiness(node)
    java_ready = False
    env = environment()
    java_name = 'bin/java.exe' if os.name == 'nt' else 'bin/java'
    java = Path(env['JAVA_HOME']) / java_name if env.get('JAVA_HOME') else (Path(shutil.which('java')) if shutil.which('java') else None)
    if java and java.is_file():
        probe = subprocess.run([str(java), '--list-modules'], capture_output=True, text=True, timeout=15)
        java_ready = probe.returncode == 0 and any(x.startswith('jdk.compiler@') for x in probe.stdout.splitlines())
    selected_jar = Path(env.get('REA_JADX_MCP_JAR', str(JAR)))
    jadx = selected_jar.is_file() and sha(selected_jar) == PIN['jadx']['sha256']
    return {'version': PIN['version'], 'runtime_ready': installed and version == PIN['version'],
            'release_archive_cached_verified': archive_cached,
            'runtime': str(CACHE), 'node': node,
            'jadx_cached_verified': jadx, 'jdk_compiler_ready': java_ready,
            'selected_jadx': str(selected_jar),
            'owned_subprocess_ready': process_ready,
            'owned_subprocess_detail': process_detail,
            'android_analysis_ready': installed and version == PIN['version'] and jadx and java_ready and process_ready,
            'javascript_analysis_ready': installed and version == PIN['version'] and process_ready,
            'scope': 'Local runtime readiness, not an APK analysis or device test',
            'transport': 'CLI; no hosted-session MCP registration implied',
            'not_installed_by_adapter': ['Frida optional npm dependency', 'Ghidra', 'IDA', 'Hopper', 'JEB'],
            'optional_note': 'Separate tools may exist outside this adapter; select and verify only when needed'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('install'); p.add_argument('--android', action='store_true')
    sub.add_parser('doctor')
    p = sub.add_parser('run'); p.add_argument('argv', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    try:
        if args.command == 'install':
            result = install(args.android)
        elif args.command == 'doctor':
            result = doctor()
        else:
            argv = args.argv[1:] if args.argv[:1] == ['--'] else args.argv
            if not argv:
                raise RuntimeError('Pass an REA command after run --')
            if argv[0] in ('setup', 'update', 'uninstall') or '--update' in argv:
                raise RuntimeError('Global configuration/version changes are outside this pinned launcher; use an explicitly reviewed maintenance task')
            if not runtime_present():
                install()
            env = environment()
            raise SystemExit(subprocess.call([node_path(), str(ENTRY), *argv], env=env))
        print(json.dumps(result, indent=2))
        return 0
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        print(json.dumps({'status': 'failed', 'error': str(exc)}), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
