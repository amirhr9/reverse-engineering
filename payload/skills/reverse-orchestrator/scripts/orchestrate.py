#!/usr/bin/env python3
"""Resumable reverse-engineering cases, core adapters and optional REA analysis."""
import argparse
import contextlib
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import signal
import subprocess
import sys
import time
import zipfile

DEPENDENCIES = {
    'reverse-skill': 'scripts/tool.py', 'apktool': 'scripts/apktool.py',
    'android-test': 'scripts/android_test.py', 'awesome-hacking': 'scripts/catalog.py',
}
OPTIONAL_DEPENDENCIES = {'rea': 'scripts/rea.py'}
SKILLS = Path(os.environ.get('REVERSE_SKILLS_ROOT', Path(__file__).resolve().parents[2]))


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def write_json(path, data):
    path = Path(path)
    temp = path.with_name(path.name + '.tmp')
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    os.replace(temp, path)


def resolve(name):
    if name == 'rea':
        # Ship the optional tool with this orchestrator; no separate skill record is required.
        embedded = Path(__file__).resolve().parents[1] / 'backends/rea'
        if (embedded / 'scripts/rea.py').is_file():
            return embedded
    matches = []
    for p in SKILLS.glob('*/SKILL.md'):
        text = p.read_text(encoding='utf-8')
        front = text.split('---', 2)[1] if text.startswith('---') else ''
        if re.search(r'^name:\s*[\"\']?' + re.escape(name) + r'[\"\']?\s*$', front, re.M):
            matches.append(p.parent)
    if len(matches) != 1:
        raise RuntimeError(f'{name}: expected one active installation, found {len(matches)}')
    root = matches[0]
    entry = {**DEPENDENCIES, **OPTIONAL_DEPENDENCIES}[name]
    if not (root / entry).is_file():
        raise RuntimeError(f'{name}: adapter is missing')
    return root


def adapter(name, *args):
    if name == 'apktool':
        resolve('apktool')  # Keep dependency diagnostics explicit; one execution route.
        return [sys.executable, str(resolve('reverse-skill') / DEPENDENCIES['reverse-skill']),
                'apktool', *map(str, args)]
    entry = {**DEPENDENCIES, **OPTIONAL_DEPENDENCIES}[name]
    return [sys.executable, str(resolve(name) / entry), *map(str, args)]


def plain(args, timeout=60):
    r = subprocess.run(list(map(str, args)), capture_output=True, text=True, timeout=timeout)
    if r.returncode:
        raise RuntimeError((r.stderr or r.stdout)[-1600:])
    return r.stdout.strip()


def source():
    return Path(plain(adapter('reverse-skill', 'source')))


@contextlib.contextmanager
def locked(case):
    case = Path(case).resolve()
    if not (case / 'state.json').is_file():
        raise RuntimeError('Not an orchestrator case: state.json is missing')
    with (case / '.orchestrator.lock').open('a') as f:
        if os.name == 'posix':
            import fcntl
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise RuntimeError('Another operation is using this case')
        elif os.name == 'nt':
            import msvcrt
            try:
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError:
                raise RuntimeError('Another operation is using this case')
        state = json.loads((case / 'state.json').read_text(encoding='utf-8'))
        if state.get('schema_version') != 1:
            raise RuntimeError('Unsupported case schema')
        recover_attempts(case, state)
        # A terminated process must never leave a false running/pass result.
        for step in state['steps'].values():
            if step['status'] == 'running':
                step.update(status='interrupted', error='Previous process ended before recording completion')
        try:
            yield case, state
        finally:
            state['updated_at'] = now()
            write_json(case / 'state.json', state)
            sync_workitems(case, state)


def sync_workitems(case, state):
    rows = ['# Work Items', '', '| ID | title | role | targets | surface | status | evidence | notes |',
            '|----|-------|------|---------|---------|--------|----------|-------|']
    for i, (name, item) in enumerate(state['steps'].items(), 1):
        status = {'passed': 'done', 'failed': 'blocked', 'interrupted': 'blocked',
                  'running': 'in_progress', 'skipped': 'cancelled'}.get(item['status'], 'pending')
        refs = ', '.join(e['id'] for e in state['evidence'] if e['step'] == name)
        rows.append(f'| WI-{i:03d} | {name} | lead | sample | analysis | {status} | {refs} | {item["status"]} |')
    (case / 'workitems.md').write_text('\n'.join(rows) + '\n')


def timeline(case, action, summary, refs=()):
    with (case / 'timeline.md').open('a') as f:
        f.write(f'\n## {now()} | lead | {action}\n- action: {action}\n'
                f'- result_summary: {summary.replace(chr(10), " ")}\n'
                f'- evidence_ids: [{", ".join(refs)}]\n')


def evidence(case, state, path, step, command='local observation'):
    path = Path(path).resolve()
    if not path.is_file() or not path.is_relative_to(case):
        raise RuntimeError('Evidence must be an existing case-local regular file')
    rel = str(path.relative_to(case))
    numbers = [int(x['id'][2:]) for x in state['evidence'] if re.fullmatch(r'E-\d+', x['id'])]
    numbers += [int(p.stem[2:]) for p in (case / 'evidence').glob('E-*.md') if re.fullmatch(r'E-\d+', p.stem)]
    eid = f'E-{max(numbers, default=0) + 1:03d}'
    item = {'id': eid, 'path': rel, 'sha256': digest(path), 'observed_at': now(), 'step': step}
    state['evidence'].append(item)
    wi = list(state['steps']).index(step) + 1 if step in state['steps'] else None
    (case / 'evidence' / f'{eid}.md').write_text(
        f'### {eid}\n- title: {step}: {path.name}\n- observed_at: {item["observed_at"]}\n'
        '- severity: info\n- status: observed\n'
        f'- source_type: file\n- source_ref: {rel}\n- content_hash: {item["sha256"]}\n'
        f'- artifact_path: {rel}\n- repro_command: |\n    {command}\n'
        f'- linked_workitem: {"WI-" + format(wi, "03d") if wi else "n/a"}\n- supersedes: none\n')
    return eid


def recover_attempts(case, state):
    """Reconcile durable logs with a checkpoint lost during process/filesystem interruption."""
    known = {a.get('stdout') for item in state['steps'].values() for a in item['attempts']}
    for folder in sorted((case / 'runs').glob('*')):
        match = re.fullmatch(r'([a-z][a-z0-9-]{0,39})-(\d+)', folder.name)
        stdout = folder / 'stdout.txt'
        rel = str(stdout.relative_to(case))
        if not match or not folder.is_dir() or rel in known:
            continue
        name = match.group(1)
        metadata = folder / 'command.json'
        record = json.loads(metadata.read_text(encoding='utf-8')) if metadata.is_file() else {
            'argv': [], 'stdout': rel, 'stderr': str((folder / 'stderr.txt').relative_to(case))}
        record['stdout'] = rel
        record['recovered_at'] = now()
        record['previous_evidence_ids'] = record.get('evidence_ids', [])
        item = state['steps'].setdefault(name, {'status': 'pending', 'attempts': []})
        item['attempts'].append(record)
        item.update(status='interrupted', error='Recovered an uncheckpointed attempt; inspect logs and rerun')
        refs = []
        for p in (stdout, folder / 'stderr.txt'):
            if p.is_file():
                refs.append(evidence(case, state, p, name, shlex.join(record.get('argv', [])) or 'Interrupted command; exact argv unavailable'))
        record['evidence_ids'] = refs
        timeline(case, 'recover', folder.name + ': preserved logs; completion not assumed', refs)
        state['notes'].append('Recovered ' + folder.name + ' from logs after missing checkpoint; recorded results require review')


def ensure_input(case, state):
    inp = state['input']
    if inp.get('path'):
        p = (case / inp['path']).resolve()
        if not p.is_relative_to(case) or not p.is_file() or digest(p) != inp['sha256']:
            raise RuntimeError('Input copy is missing or has changed; preserve it and create a new case')
        return p
    raise RuntimeError('This step requires a local file; the case contains a URL only')


def run_step(case, state, name, argv, timeout=300, success=None, repeat=False, metadata_only=False):
    if not metadata_only:
        if not (case / 'scope.md').is_file():
            raise RuntimeError('Route the case before specialist execution')
        plain((['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', source() / 'skills/scripts/case-guard.ps1', '-CaseRoot', case] if os.name == 'nt' else ['bash', source() / 'skills/scripts/case-guard.sh', '--case-root', case]), 30)
    item = state['steps'].setdefault(name, {'status': 'pending', 'attempts': []})
    if item['status'] == 'passed' and not repeat:
        return {'status': 'already_passed', 'step': name, 'next': next_step(state)}
    stored = [int(p.name.rsplit('-', 1)[1]) for p in (case / 'runs').glob(name + '-*')
              if re.fullmatch(re.escape(name) + r'-\d+', p.name)]
    attempt = max([len(item['attempts']), *stored]) + 1
    folder = case / 'runs' / f'{name}-{attempt:03d}'
    folder.mkdir(parents=True, exist_ok=False)
    record = {'started_at': now(), 'argv': list(map(str, argv)), 'timeout_seconds': timeout,
              'cwd': str(case), 'stdout': str((folder / 'stdout.txt').relative_to(case)),
              'stderr': str((folder / 'stderr.txt').relative_to(case))}
    item.update(status='running', error=None)
    item['attempts'].append(record)
    write_json(case / 'state.json', state)
    timeline(case, name, f'Start attempt {attempt}')
    proc = None
    error = None
    try:
        with (folder / 'stdout.txt').open('w') as out, (folder / 'stderr.txt').open('w') as err:
            proc = subprocess.Popen(record['argv'], cwd=case, stdin=subprocess.DEVNULL,
                                    stdout=out, stderr=err, start_new_session=(os.name == 'posix'))
            try:
                code = proc.wait(timeout=timeout)
            except (subprocess.TimeoutExpired, KeyboardInterrupt):
                (os.killpg(proc.pid, signal.SIGTERM) if os.name == 'posix' else proc.terminate())
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    (os.killpg(proc.pid, signal.SIGKILL) if os.name == 'posix' else proc.kill())
                    proc.wait()
                raise RuntimeError('Operation interrupted or exceeded its time limit; logs were preserved')
        record['returncode'] = code
        if code:
            raise RuntimeError(f'{name} exited {code}; see {record["stderr"]} and {record["stdout"]}')
        if success:
            success(folder)
        item['status'] = 'passed'
    except Exception as exc:
        error = str(exc)
        item.update(status='failed', error=error)
    record['ended_at'] = now()
    record['status'] = item['status']
    if error:
        record['error'] = error
    ids = []
    command = shlex.join(record['argv'])
    for path in [folder / 'stdout.txt', folder / 'stderr.txt']:
        if path.is_file():
            ids.append(evidence(case, state, path, name, command))
    record['evidence_ids'] = ids
    write_json(folder / 'command.json', record)
    timeline(case, name, item['status'], ids)
    if error:
        raise RuntimeError(error)
    return {'status': 'passed', 'step': name, 'evidence_ids': ids, 'next': next_step(state)}


def next_step(state):
    for name, item in state['steps'].items():
        if item['status'] not in ('passed', 'skipped'):
            return {'step': name, 'status': item['status'], 'error': item.get('error')}
    return {'step': 'report', 'status': 'ready', 'note': 'Review completeness and limitations before handoff'}


def kind(path):
    with path.open('rb') as f:
        magic = f.read(16)
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            names = set(z.namelist())
        if 'BundleConfig.pb' in names or 'base/manifest/AndroidManifest.xml' in names:
            return 'android-bundle'
        if any(n.lower().endswith('.apk') for n in names):
            return 'android-splits'
        if 'AndroidManifest.xml' in names:
            return 'apk'
        return 'archive'
    if magic.startswith(b'\x7fELF'): return 'elf'
    if magic.startswith(b'MZ'): return 'pe'
    if magic[:4] in (bytes.fromhex(x) for x in ('feedface', 'cefaedfe', 'feedfacf', 'cffaedfe', 'cafebabe')):
        return 'macho-or-java'
    if magic.startswith(b'dex\n'): return 'dex'
    if path.suffix.lower() in ('.pcap', '.pcapng'): return 'capture'
    if path.suffix.lower() in ('.js', '.ts', '.py', '.java', '.kt', '.smali', '.c', '.cpp'):
        return 'source'
    return 'unknown'


def init_case(args):
    project = Path(args.project).resolve()
    name = args.name or ('case-' + dt.datetime.now().strftime('%Y%m%d-%H%M%S'))
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,79}', name):
        raise RuntimeError('Case name must be 1–80 letters, digits, underscores or hyphens')
    dest = project / 'work' / name
    dest.mkdir(parents=True, exist_ok=False, mode=0o700)
    for sub in ('input', 'evidence', 'runs', 'analysis', 'notes', 'report', 'artifacts'):
        (dest / sub).mkdir(mode=0o700)
    inp = {'url': args.url} if args.url else {}
    if args.sample:
        original = Path(args.sample).resolve(strict=True)
        if not original.is_file(): raise RuntimeError('Sample must be a regular file')
        copied = dest / 'input' / original.name
        shutil.copyfile(original, copied)
        if digest(original) != digest(copied): raise RuntimeError('Input changed while copying')
        copied.chmod(0o400)
        inp = {'original_path': str(original), 'path': str(copied.relative_to(dest)),
               'sha256': digest(copied), 'size_bytes': copied.stat().st_size, 'kind': kind(copied)}
    steps = ['route', 'triage']
    if inp.get('kind') == 'apk':
        steps += ['inspect', 'decode', 'analysis']
        if args.goal == 'rebuild': steps += ['build', 'sign', 'smoke']
        elif args.goal == 'test': steps += ['smoke']
    else:
        steps += ['catalog', 'analysis']
    state = {'schema_version': 1, 'case_id': name, 'created_at': now(), 'updated_at': now(),
             'goal': args.goal, 'hint': args.hint, 'input': inp,
             'steps': {x: {'status': 'pending', 'attempts': []} for x in steps},
             'evidence': [], 'findings': [], 'notes': [], 'artifacts': {}}
    write_json(dest / 'state.json', state)
    (dest / 'timeline.md').write_text('# Timeline\n', encoding='utf-8')
    if args.sample: evidence(dest, state, copied, 'triage', 'Copy the supplied input; verify SHA-256')
    write_json(dest / 'state.json', state)
    sync_workitems(dest, state)
    timeline(dest, 'init', f'Created case for {inp.get("kind", "url")} with goal {args.goal}')
    return {'case': str(dest), 'input': inp, 'next': next_step(state)}


def doctor():
    deps = {}
    for name in DEPENDENCIES:
        try:
            root = resolve(name)
            deps[name] = {'installed': True, 'path': str(root), 'adapter': DEPENDENCIES[name]}
        except RuntimeError as exc:
            deps[name] = {'installed': False, 'error': str(exc)}
    runtime = {}
    for binary in ('java', 'keytool', 'jarsigner', 'file', 'readelf', 'objdump', 'strings', 'adb', 'docker', 'node'):
        runtime[binary] = shutil.which(binary)
    if deps['android-test']['installed']:
        try: runtime['android'] = json.loads(plain(adapter('android-test', 'doctor'), 45))
        except Exception as exc: runtime['android'] = {'error': str(exc)}
    if deps['apktool']['installed']:
        root = Path(os.environ.get('XDG_DATA_HOME', Path.home() / '.local/share'))
        jar = root / 'apktool' / 'apktool_3.0.3.jar'
        runtime['apktool_cached'] = jar.is_file()
        runtime['apktool_note'] = 'Pinned launcher downloads and verifies the JAR on first use if missing'
    optional = {}
    for name, entry in OPTIONAL_DEPENDENCIES.items():
        try:
            root = resolve(name)
            optional[name] = {'installed': True, 'path': str(root), 'adapter': entry,
                              'readiness': json.loads(plain(adapter(name, 'doctor'), 45))}
        except (RuntimeError, OSError, ValueError, subprocess.SubprocessError) as exc:
            optional[name] = {'ready': False, 'error': str(exc)}
    return {'dependencies': deps, 'runtime': runtime, 'optional_backends': optional,
            'connections_ready': all(d['installed'] for d in deps.values()),
            'device_test_performed': False, 'scope': 'Read-only readiness; no device or paid service allocated'}


def run_rea(case, state, args):
    argv = args.argv[1:] if args.argv[:1] == ['--'] else args.argv
    if not argv:
        raise RuntimeError('rea requires an REA command after --')
    if not 1 <= args.timeout <= 1800:
        raise RuntimeError('Timeout must be 1–1800 seconds')
    # Bind the convenience selector to the immutable copied input, never its source path.
    if '@input' in argv:
        sample = ensure_input(case, state)
        argv = [str(sample) if arg == '@input' else arg for arg in argv]
    return run_step(case, state, 'rea-analysis', adapter('rea', 'run', '--', *argv),
                    args.timeout, repeat=True)


def route(case, state):
    src = source()
    inp = state['input']
    hint = state['hint'] + ' ' + inp.get('kind', '')
    if os.name == 'nt':
        argv = ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', src / 'skills/scripts/case-init.ps1',
                '-Hint', hint, '-CaseName', state['case_id'], '-ProjectRoot', case.parent.parent]
        if inp.get('path'): argv += ['-Sample', ensure_input(case, state), '-Preset', 'offline-sample']
        else: argv += ['-TargetUrl', inp['url']]
    else:
        argv = ['bash', src / 'skills/scripts/case-init.sh', '--hint', hint,
                '--case-name', state['case_id'], '--project-root', case.parent.parent]
        if inp.get('path'): argv += ['--sample', ensure_input(case, state), '--preset', 'offline-sample']
        else: argv += ['--target-url', inp['url']]
    def after(folder):
        # case-init creates scope/timeline/workitems; preserve the central history too.
        scope = (case / 'scope.md').read_text(encoding='utf-8')
        match = re.search(r'^- primary_skill:\s*(.+)$', scope, re.M)
        if not match: raise RuntimeError('Reverse Skill did not return a specialist guide')
        relative = 'skills/' + match.group(1).strip()
        guide = (src / relative).resolve()
        if not guide.is_relative_to(src) or not guide.is_file(): raise RuntimeError('Invalid specialist route')
        state['route'] = {'guide': relative, 'guide_sha256': digest(guide),
                          'restored_source': str(src), 'hint': hint}
        write_json(case / 'analysis/route.json', state['route'])
        evidence(case, state, case / 'analysis/route.json', 'route', shlex.join(map(str, argv)))
        plain((['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', src / 'skills/scripts/case-guard.ps1', '-CaseRoot', case, '-InputsOnly'] if os.name == 'nt' else ['bash', src / 'skills/scripts/case-guard.sh', '--case-root', case, '--inputs-only']), 30)
    history = (case / 'timeline.md').read_text(encoding='utf-8')
    try:
        return run_step(case, state, 'route', argv, success=after, metadata_only=True)
    finally:
        current = (case / 'timeline.md').read_text(encoding='utf-8')
        if not current.startswith(history):
            (case / 'timeline.md').write_text(history + '\n' + current, encoding='utf-8')


def triage(case, state):
    if state['steps']['triage']['status'] == 'passed': return {'status': 'already_passed', 'next': next_step(state)}
    data = {'input': state['input'], 'observed_at': now(), 'scope': 'Format metadata; no code execution'}
    if state['input'].get('path'):
        p = ensure_input(case, state)
        data['kind'] = kind(p)
        if zipfile.is_zipfile(p):
            with zipfile.ZipFile(p) as z:
                entries = z.infolist()
                data['archive'] = {'entries': len(entries), 'uncompressed_bytes': sum(x.file_size for x in entries),
                    'listing_truncated': len(entries) > 5000, 'listing': [x.filename for x in entries[:5000]],
                    'native_abis': sorted({x.filename.split('/')[1] for x in entries
                        if x.filename.startswith('lib/') and x.filename.endswith('.so') and len(x.filename.split('/')) >= 3})}
        if shutil.which('file'): data['file_description'] = plain(['file', '-b', p])
    else: data['kind'] = 'url'; data['network_requests_performed'] = False
    out = case / 'analysis/triage.json'
    write_json(out, data)
    eid = evidence(case, state, out, 'triage')
    state['steps']['triage']['status'] = 'passed'
    timeline(case, 'triage', 'Recorded format metadata', [eid])
    return {'status': 'passed', 'triage': data, 'next': next_step(state)}


def android_info(case, state):
    apk = ensure_input(case, state)
    def after(folder):
        info = json.loads((folder / 'stdout.txt').read_text(encoding='utf-8'))
        if not info.get('package'):
            raise RuntimeError('Manifest package unavailable; restore Android SDK before inspect/test')
        write_json(case / 'analysis/android.json', info)
        evidence(case, state, case / 'analysis/android.json', 'inspect')
    return run_step(case, state, 'inspect', adapter('android-test', 'inspect', apk), 120, after, metadata_only=True)


def decode(case, state):
    apk = ensure_input(case, state)
    if state['input'].get('kind') != 'apk': raise RuntimeError('Decode requires a standalone APK; resolve bundles/splits first')
    attempt = len(state['steps'].setdefault('decode', {'status': 'pending', 'attempts': []})['attempts']) + 1
    out = case / 'analysis' / f'decoded-{attempt:03d}'
    def after(folder):
        manifest = out / 'AndroidManifest.xml'
        if not manifest.is_file(): raise RuntimeError('Decoded manifest is missing')
        state['artifacts']['decoded'] = str(out.relative_to(case))
        # The decoded tree is editable; hash an immutable snapshot instead.
        snapshot = folder / 'AndroidManifest.xml'
        shutil.copyfile(manifest, snapshot)
        evidence(case, state, snapshot, 'decode')
    return run_step(case, state, 'decode', adapter('apktool', 'd', apk, '-o', out,
                    '-p', case / 'analysis/frameworks'), 600, after)


def build(case, state):
    ensure_input(case, state)
    decoded = state['artifacts'].get('decoded')
    if not decoded: raise RuntimeError('Decode the APK before building')
    attempt = len(state['steps'].setdefault('build', {'status': 'pending', 'attempts': []})['attempts']) + 1
    out = case / 'artifacts' / f'rebuilt-{attempt:03d}-unsigned.apk'
    def after(folder):
        if not zipfile.is_zipfile(out): raise RuntimeError('Build did not produce an APK')
        state['artifacts']['unsigned_apk'] = str(out.relative_to(case))
        evidence(case, state, out, 'build')
    return run_step(case, state, 'build', adapter('apktool', 'b', case / decoded,
                    '-o', out, '-p', case / 'analysis/frameworks'), 600, after)


def sdk_tool(name):
    existing = shutil.which(name)
    if existing: return Path(existing)
    home = Path(os.environ.get('ANDROID_TEST_HOME', Path.home() / '.local/share/android-test'))
    sdk = Path(os.environ.get('ANDROID_SDK_ROOT', home / 'sdk'))
    options = sorted((sdk / 'build-tools').glob('*/' + name), reverse=True)
    if options: return options[0]
    raise RuntimeError(f'{name} is missing; restore Android Test SDK build-tools')


def sign(case, state):
    if state['steps'].get('sign', {}).get('status') == 'passed':
        return {'status': 'already_passed', 'step': 'sign', 'next': next_step(state)}
    unsigned = state['artifacts'].get('unsigned_apk')
    if not unsigned: raise RuntimeError('Build an unsigned APK first')
    signer, align = sdk_tool('apksigner'), sdk_tool('zipalign')
    keytool = shutil.which('keytool')
    if not keytool: raise RuntimeError('Java keytool is missing')
    # A disposable debug identity, never an original or production signing key.
    key = case / 'artifacts/debug-test.keystore'
    if not key.exists():
        plain([keytool, '-genkeypair', '-keystore', key, '-storepass', 'android', '-keypass', 'android',
               '-alias', 'androiddebugkey', '-dname', 'CN=Reverse Orchestrator Test',
               '-keyalg', 'RSA', '-keysize', '2048', '-validity', '3650'], 60)
        key.chmod(0o600)
    n = len(state['steps'].setdefault('sign', {'status': 'pending', 'attempts': []})['attempts']) + 1
    aligned = case / 'artifacts' / f'rebuilt-{n:03d}-aligned.apk'
    signed = case / 'artifacts' / f'rebuilt-{n:03d}-debug.apk'
    plain([align, '-p', '4', case / unsigned, aligned], 120)
    def after(folder):
        verify = plain([signer, 'verify', '--verbose', '--print-certs', signed], 120)
        (folder / 'signature-verification.txt').write_text(verify + '\n', encoding='utf-8')
        evidence(case, state, folder / 'signature-verification.txt', 'sign', shlex.join([str(signer), 'verify', '--verbose', '--print-certs', str(signed)]))
        state['artifacts']['signed_apk'] = str(signed.relative_to(case))
        evidence(case, state, signed, 'sign')
    return run_step(case, state, 'sign', [signer, 'sign', '--ks', key, '--ks-pass', 'pass:android',
                    '--key-pass', 'pass:android', '--out', signed, aligned], 120, after)


def smoke(case, state, args):
    if state['input'].get('kind') != 'apk': raise RuntimeError('Smoke requires a standalone APK, not an archive/bundle/split container')
    if state['goal'] == 'rebuild' and not state['artifacts'].get('signed_apk'):
        raise RuntimeError('Rebuild smoke requires the signed rebuilt APK; it must not test the original by accident')
    apk = case / state['artifacts']['signed_apk'] if state['artifacts'].get('signed_apk') else ensure_input(case, state)
    out = case / 'analysis' / ('device-' + str(len(state['steps'].setdefault('smoke', {'status': 'pending', 'attempts': []})['attempts']) + 1))
    argv = adapter('android-test', 'smoke', apk, '--out', out)
    if args.expect_text: argv += ['--expect-text', args.expect_text]
    if args.package: argv += ['--package', args.package]
    def after(folder):
        result = json.loads((out / 'result.json').read_text(encoding='utf-8'))
        if result.get('status') != 'launch_and_capture_passed': raise RuntimeError('Device smoke did not pass')
    try:
        return run_step(case, state, 'smoke', argv, 1200, after)
    finally:
        if out.exists():
            for p in sorted(out.rglob('*')):
                if p.is_file(): evidence(case, state, p, 'smoke', shlex.join(argv))
        # Android Test smoke has its own cleanup; retry owned-resource cleanup on failure.
        if state['steps']['smoke']['status'] == 'failed':
            try: plain(adapter('android-test', 'stop'), 60)
            except Exception as exc: state['notes'].append('Cleanup needs verification: ' + str(exc))


def catalog(case, state, query):
    attempt = len(state['steps'].setdefault('catalog', {'status': 'pending', 'attempts': []})['attempts']) + 1
    def after(folder):
        data = json.loads((folder / 'stdout.txt').read_text(encoding='utf-8'))
        write_json(case / 'analysis' / f'catalog-{attempt:03d}.json', data)
    return run_step(case, state, 'catalog', adapter('awesome-hacking', query), success=after, repeat=True, metadata_only=True)


def record_finding(case, state, args):
    selected = [x for x in state['evidence'] if x['id'] in args.evidence]
    if len(selected) != len(set(args.evidence)): raise RuntimeError('Finding references unknown evidence IDs')
    for e in selected:
        if digest(case / e['path']) != e['sha256']: raise RuntimeError('Evidence changed: ' + e['id'])
    if args.status == 'validated':
        if len({x['sha256'] for x in selected}) < 2 or not args.validation:
            raise RuntimeError('Validated finding needs two distinct artifacts and explicit validation rationale')
    item = {'id': f'F-{len(state["findings"]) + 1:03d}', 'title': args.title,
            'status': args.status, 'severity': args.severity, 'location': args.location,
            'evidence_ids': list(dict.fromkeys(args.evidence)), 'explanation': args.explanation,
            'validation': args.validation, 'created_at': now()}
    state['findings'].append(item)
    timeline(case, 'finding', item['id'] + ': ' + args.title, item['evidence_ids'])
    return item


def verify(case, state):
    errors = []
    for item in state['evidence']:
        path = (case / item['path']).resolve()
        if not path.is_relative_to(case) or not path.is_file() or digest(path) != item['sha256']:
            errors.append({'id': item['id'], 'path': item['path'], 'error': 'missing, outside case, or hash mismatch'})
    return {'status': 'passed' if not errors else 'failed', 'checked': len(state['evidence']), 'errors': errors}


def rea_attempts(state):
    """Keep one successful REA command from concealing a different failed analysis."""
    rows = []
    for index, attempt in enumerate(state['steps'].get('rea-analysis', {}).get('attempts', []), 1):
        argv = attempt.get('argv', [])
        try:
            cli = argv[argv.index('run') + 1:]
            if cli[:1] == ['--']:
                cli = cli[1:]
        except ValueError:
            cli = []
        code = attempt.get('returncode')
        status = attempt.get('status')
        if status not in ('passed', 'failed', 'interrupted'):
            status = 'interrupted' if code is None else ('passed' if code == 0 else 'failed')
        rows.append({'attempt': index, 'operation': cli[0] if cli else 'unknown',
                     'help_only': '--help' in cli or '--schema' in cli,
                     'status': status, 'returncode': code,
                     'stdout': attempt.get('stdout'), 'stderr': attempt.get('stderr'),
                     'evidence_ids': attempt.get('evidence_ids', [])})
    return rows


def report(case, state):
    integrity = verify(case, state)
    if integrity['status'] != 'passed': raise RuntimeError('Evidence integrity failed: ' + json.dumps(integrity['errors']))
    lines = [f'# Reverse engineering case: {state["case_id"]}', '', '## Scope',
             f'- Goal: {state["goal"]}', f'- Task: {state["hint"]}', '- Scope record: scope.md',
             f'- Input: {json.dumps(state["input"], ensure_ascii=False)}', '', '## Execution',
             '| Step | Status | Error |', '|---|---|---|']
    for name, item in state['steps'].items():
        lines.append(f'| {name} | {item["status"]} | {(item.get("error") or item.get("reason") or "").replace(chr(10), " ").replace("|", "/")} |')
    specialist_runs = rea_attempts(state)
    if specialist_runs:
        lines += ['', '### REA command outcomes',
                  'The execution table shows the latest attempt only. Each operation below retains its own outcome; a successful help or Flutter query does not establish Android/JADX readiness.',
                  '', '| Attempt | Operation | Kind | Status | Evidence |', '|---|---|---|---|---|']
        for item in specialist_runs:
            lines.append(f'| {item["attempt"]} | {item["operation"]} | {"help/schema only" if item["help_only"] else "operation"} | {item["status"]} | {", ".join(item["evidence_ids"])} |')
    lines += ['', '## Evidence', '| ID | Artifact | SHA-256 |', '|---|---|---|']
    for e in state['evidence']: lines.append(f'| {e["id"]} | {e["path"]} | {e["sha256"]} |')
    lines += ['', '## Findings']
    if not state['findings']: lines.append('No findings recorded. Successful tool execution alone establishes no security conclusion.')
    for f in state['findings']:
        lines += ['', f'### {f["id"]}', f'- title: {f["title"]}', f'- status: {f["status"]}',
                  f'- severity: {f["severity"]}', f'- location: {f["location"]}',
                  f'- confidence: {"high" if f["status"] == "validated" else "medium"}',
                  f'- evidence_ids: [{", ".join(f["evidence_ids"])}]',
                  f'- impact: {f["explanation"]}', f'- repro_steps: {f["validation"] or "See linked evidence and command logs"}']
    lines += ['', '## Path', '', '### P-001', '- title: Recorded analysis workflow',
              '- path_type: callflow', '- start: Supplied input', '- goal: ' + state['goal'], '- steps:']
    for i, e in enumerate(state['evidence'], 1): lines.append(f'  {i}. action: {e["step"]} — evidence: {e["id"]} — finding: none')
    lines += ['- residual_risks: Coverage and device limitations below', '', '## Limitations',
              '- Decode/build/sign are separate from a real device smoke test.',
              '- Smoke validates launch/capture and optional text only; expand business workflow checks separately.',
              '- Routing/catalogue entries do not mean every specialist tool is installed.',
              '- Debug signing changes APK identity; original signing keys and server behavior are not reproduced.',
              '- Secrets, personal data and application payloads may occur in local evidence; redact before sharing.']
    if state['steps'].get('smoke', {}).get('status') != 'passed': lines.append('- No passing Android device test is recorded for this case.')
    lines += ['- ' + x for x in state['notes']]
    lines += ['', '## Timeline', 'See timeline.md for command attempts and evidence references.', '']
    path = case / 'report/report.md'
    path.write_text('\n'.join(lines))
    write_json(case / 'report/summary.json', {'case_id': state['case_id'], 'steps': state['steps'],
        'findings': state['findings'], 'integrity': integrity, 'next': next_step(state),
        'rea_attempts': specialist_runs})
    return {'report': str(path), 'integrity': integrity, 'next': next_step(state)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='cmd', required=True)
    sub.add_parser('doctor')
    a = sub.add_parser('init'); a.add_argument('--project', required=True); a.add_argument('--name')
    inp = a.add_mutually_exclusive_group(required=True); inp.add_argument('--sample'); inp.add_argument('--url')
    a.add_argument('--hint', required=True); a.add_argument('--goal', choices=['analyze', 'test', 'rebuild'], default='analyze')
    for cmd in ('status', 'next', 'route', 'triage', 'inspect', 'decode', 'build', 'sign', 'smoke', 'catalog', 'finding', 'evidence', 'note', 'exec', 'rea', 'skip', 'reset', 'report', 'verify', 'review', 'guide'):
        a = sub.add_parser(cmd); a.add_argument('--case', required=True)
        if cmd == 'smoke': a.add_argument('--expect-text'); a.add_argument('--package')
        if cmd == 'catalog': a.add_argument('--query', required=True)
        if cmd == 'finding':
            a.add_argument('--title', required=True); a.add_argument('--location', required=True)
            a.add_argument('--explanation', required=True); a.add_argument('--evidence', nargs='+', required=True)
            a.add_argument('--status', choices=['candidate', 'validated', 'false_positive'], default='candidate')
            a.add_argument('--severity', choices=['critical', 'high', 'medium', 'low', 'info', 'n/a_re'], default='n/a_re')
            a.add_argument('--validation')
        if cmd == 'evidence': a.add_argument('--file', required=True); a.add_argument('--step', default='analysis'); a.add_argument('--repro', required=True)
        if cmd in ('note', 'skip', 'reset'): a.add_argument('--reason', required=True)
        if cmd in ('skip', 'reset'): a.add_argument('--step', required=True)
        if cmd == 'exec':
            a.add_argument('--step', default='analysis'); a.add_argument('--timeout', type=int, default=300)
            a.add_argument('argv', nargs=argparse.REMAINDER)
        if cmd == 'rea':
            a.add_argument('--timeout', type=int, default=300)
            a.add_argument('argv', nargs=argparse.REMAINDER)
    args = p.parse_args()
    try:
        if args.cmd == 'doctor': result = doctor()
        elif args.cmd == 'init': result = init_case(args)
        else:
            with locked(args.case) as (case, state):
                cmd = args.cmd
                if cmd == 'status': result = state
                elif cmd == 'next': result = next_step(state)
                elif cmd == 'route': result = route(case, state)
                elif cmd == 'triage': result = triage(case, state)
                elif cmd == 'inspect': result = android_info(case, state)
                elif cmd == 'decode': result = decode(case, state)
                elif cmd == 'build': result = build(case, state)
                elif cmd == 'sign': result = sign(case, state)
                elif cmd == 'smoke': result = smoke(case, state, args)
                elif cmd == 'catalog': result = catalog(case, state, args.query)
                elif cmd == 'rea': result = run_rea(case, state, args)
                elif cmd == 'finding': result = record_finding(case, state, args)
                elif cmd == 'verify': result = verify(case, state)
                elif cmd == 'evidence': result = {'id': evidence(case, state, args.file, args.step, args.repro)}
                elif cmd == 'note':
                    state['notes'].append(args.reason); timeline(case, 'note', args.reason); result = {'recorded': True}
                elif cmd == 'skip':
                    if args.step not in state['steps']: raise RuntimeError('Unknown step')
                    if state['steps'][args.step]['status'] == 'passed': raise RuntimeError('Cannot skip a passed step')
                    state['steps'][args.step].update(status='skipped', reason=args.reason)
                    timeline(case, 'skip', args.step + ': ' + args.reason); result = next_step(state)
                elif cmd == 'reset':
                    if args.step not in state['steps']: raise RuntimeError('Unknown step')
                    names = list(state['steps'])
                    changed = names[names.index(args.step):]
                    for name in changed:
                        state['steps'][name].update(status='pending', error=None)
                    for key, step in [('decoded', 'decode'), ('unsigned_apk', 'build'), ('signed_apk', 'sign')]:
                        if step in changed: state['artifacts'].pop(key, None)
                    timeline(case, 'reset', ', '.join(changed) + ': ' + args.reason)
                    result = {'reset_steps': changed, 'next': next_step(state)}
                elif cmd == 'exec':
                    argv = args.argv[1:] if args.argv[:1] == ['--'] else args.argv
                    if not argv: raise RuntimeError('exec requires a command after --')
                    if not re.fullmatch('[a-z][a-z0-9-]{0,39}', args.step): raise RuntimeError('Invalid step name')
                    if not 1 <= args.timeout <= 1800: raise RuntimeError('Timeout must be 1–1800 seconds')
                    result = run_step(case, state, args.step, argv, args.timeout, repeat=True)
                elif cmd == 'report': result = report(case, state)
                elif cmd == 'review':
                    report(case, state)
                    argv = [sys.executable, source() / 'skills/case-review/scripts/review_case.py', case, '--verify-hashes', '--strict', '--format', 'json']
                    result = run_step(case, state, 'review', argv, 120, repeat=True, metadata_only=True)
                elif cmd == 'guide':
                    if 'route' not in state: raise RuntimeError('Route the case first')
                    guide = source() / state['route']['guide']
                    result = {'path': str(guide), 'text': guide.read_text(encoding='utf-8')}
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1 if isinstance(result, dict) and result.get('status') == 'failed' else 0
    except (RuntimeError, OSError, ValueError, subprocess.SubprocessError, zipfile.BadZipFile) as exc:
        print(json.dumps({'status': 'failed', 'error': str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
