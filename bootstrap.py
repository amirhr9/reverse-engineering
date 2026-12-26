#!/usr/bin/env python3
"""Inspect, install missing skills and bind existing installations without reinstalling them."""
import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import time

BUNDLE = Path(__file__).resolve().parent


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def name_at(path):
    try:
        text = Path(path).read_text(encoding='utf-8-sig')
        if not text.startswith('---'):
            return None
        front = text.split('---', 2)[1]
        match = re.search(r'^name:\s*[\"\']?([a-z0-9][a-z0-9-]{0,63})[\"\']?\s*$', front, re.M)
        return match.group(1) if match else None
    except (OSError, UnicodeError, IndexError):
        return None


def safe_path(root, relative):
    rel = Path(relative)
    if rel.is_absolute() or '..' in rel.parts or not rel.parts:
        raise RuntimeError('Unsafe manifest path: ' + relative)
    current = root
    for part in rel.parts:
        current = current / part
        if current.is_symlink():
            raise RuntimeError('Refuse a symlink inside a managed payload: ' + str(current))
    if not current.resolve().is_relative_to(root.resolve()):
        raise RuntimeError('Path escapes managed root')
    return current


def manifest():
    data = json.loads((BUNDLE / 'manifest.json').read_text())
    if data.get('schema') != 1:
        raise RuntimeError('Unsupported bundle schema')
    return data


def verify_bundle(data):
    checks = json.loads((BUNDLE / 'checksums.json').read_text())
    errors = []
    for rel, expected in checks['files'].items():
        p = safe_path(BUNDLE, rel)
        if not p.is_file() or sha(p) != expected:
            errors.append(rel)
    if errors:
        raise RuntimeError('Bundle integrity failure: ' + ', '.join(errors[:12]))
    for item in data['skills']:
        root = safe_path(BUNDLE, item['payload'])
        if name_at(root / 'SKILL.md') != item['name']:
            raise RuntimeError('Payload identity mismatch: ' + item['name'])


def discovery_roots(target, additional, isolated):
    roots = [target, *map(Path, additional)]
    if not isolated:
        roots += [Path.home()/'.agents/skills', Path.home()/'.claude/skills',
                  Path.home()/'.codex/skills/remote-skills', Path.home()/'.codex/skills',
                  Path.cwd()/'.agents/skills', Path.cwd()/'.codex/skills']
        if os.environ.get('CODEX_HOME'):
            roots.append(Path(os.environ['CODEX_HOME'])/'skills')
    return list(dict.fromkeys(p.expanduser().resolve() for p in roots))


def discover(roots):
    found = {}
    for root in roots:
        if not root.is_dir():
            continue
        candidates = [root/'SKILL.md', *root.glob('*/SKILL.md')]
        for container in ('remote-skills', 'skills'):
            candidates.extend((root/container).glob('*/SKILL.md'))
        for file in candidates:
            key = name_at(file)
            if key:
                found.setdefault(key, set()).add(str(file.parent.resolve()))
    return {key: sorted(values) for key, values in found.items()}


def build_plan(data, target, roots, bindings):
    inventory = discover(roots)
    rows = []
    for item in data['skills']:
        key = item['name']
        matches = inventory.get(key, [])
        if key in bindings:
            chosen = Path(bindings[key]).expanduser().resolve()
            if name_at(chosen/'SKILL.md') != key:
                raise RuntimeError('Explicit binding has a different skill identity: ' + key)
            matches = [str(chosen)]
        if len(matches) > 1:
            rows.append({'name': key, 'action': 'duplicate-conflict', 'paths': matches})
            continue
        dest = Path(matches[0]) if matches else target/key
        row = {'name': key, 'path': str(dest), 'payload': item['payload']}
        if not matches:
            row['action'] = 'destination-conflict' if dest.exists() or dest.is_symlink() else 'install-missing'
        else:
            missing, different = [], []
            for rel, expected in item['files'].items():
                p = safe_path(dest, rel)
                if not p.exists():
                    missing.append(rel)
                elif not p.is_file() or sha(p) != expected:
                    different.append(rel)
            row.update(missing=missing, different=different)
            row['action'] = ('reuse-existing-modified' if different else
                             'repair-missing-files' if missing else 'reuse-existing-exact')
            row['entry_compatible'] = all((dest/rel).is_file() and sha(dest/rel) == item['files'][rel]
                                          for rel in item['entrypoints'])
        rows.append(row)
    return {'profile': data['profile'], 'target_root': str(target), 'scan_roots': list(map(str, roots)),
            'rows': rows, 'mode': 'plan', 'no_reinstallation': True}


def copy_missing(src, dest, expected, mode):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() or dest.is_symlink():
        raise RuntimeError('Refuse overwrite: ' + str(dest))
    fd, staged = tempfile.mkstemp(prefix='.bundle-file-', dir=dest.parent)
    try:
        with os.fdopen(fd, 'wb') as out, src.open('rb') as stream:
            shutil.copyfileobj(stream, out)
            out.flush(); os.fsync(out.fileno())
        if sha(staged) != expected:
            raise RuntimeError('Staged file integrity failure')
        os.chmod(staged, mode & 0o777)
        # Exclusive publication: a concurrent writer can never be overwritten.
        os.link(staged, dest)
    finally:
        Path(staged).unlink(missing_ok=True)


@contextlib.contextmanager
def lock_at(state):
    state.mkdir(parents=True, exist_ok=True)
    with (state/'install.lock').open('a') as stream:
        if os.name == 'posix':
            import fcntl
            fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def apply(data, plan, state):
    bad = [r for r in plan['rows'] if r['action'].endswith('conflict')]
    if bad:
        raise RuntimeError('Resolve duplicate/destination conflicts with --bindings; no skills were changed')
    if os.name != 'posix':
        raise RuntimeError('This integration needs POSIX symlinks and fcntl; use Linux/WSL rather than claiming native Windows readiness')
    installed, repaired, selected = [], [], {}
    by_name = {x['name']: x for x in data['skills']}
    with lock_at(state):
        view = state/'view'; view.mkdir(exist_ok=True)
        for row in plan['rows']:
            item = by_name[row['name']]
            src = safe_path(BUNDLE, item['payload']); dest = Path(row['path'])
            if row['action'] == 'install-missing':
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.mkdir(exist_ok=False)
                needed = list(item['files'])
                installed.append(row['name'])
            elif row['action'] == 'repair-missing-files':
                needed = row['missing']; repaired.append(row['name'])
            else:
                needed = []
            for rel in needed:
                copy_missing(safe_path(src, rel), safe_path(dest, rel), item['files'][rel],
                             item['modes'].get(rel, 0o644))
            if name_at(dest/'SKILL.md') != row['name']:
                raise RuntimeError('Identity changed during installation: ' + row['name'])
            link = view/row['name']
            if link.is_symlink():
                if link.resolve() != dest.resolve():
                    raise RuntimeError('Existing binding points elsewhere; inspect it before changing: ' + str(link))
            elif link.exists():
                raise RuntimeError('Registry view collision: ' + str(link))
            else:
                link.symlink_to(dest.resolve(), target_is_directory=True)
            compatible = all((dest/rel).is_file() and sha(dest/rel) == item['files'][rel]
                             for rel in item['entrypoints'])
            selected[row['name']] = {'path': str(dest.resolve()), 'entry_compatible': compatible,
                                     'status': row['action'], 'entrypoints': item['entrypoints'],
                                     'critical_hashes': {rel: item['files'][rel] for rel in item['entrypoints']}}
        result = {'schema': 1, 'profile': data['profile'], 'bundle_id': data['bundle_id'],
                  'skills': selected, 'view_root': str(view.resolve()), 'created_at': time.time(),
                  'installed': installed, 'repaired': repaired,
                  'reused': [r['name'] for r in plan['rows'] if r['name'] not in installed+repaired],
                  'runtime_installation_performed': False, 'credentials_copied': False,
                  'client_registration_performed': False}
        fd, temp = tempfile.mkstemp(prefix='.registry-', dir=state)
        with os.fdopen(fd, 'w') as stream:
            json.dump(result, stream, ensure_ascii=False, indent=2)
        os.replace(temp, state/'registry.json')
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=Path.home()/'.agents/skills')
    p.add_argument('--scan-root', action='append', default=[])
    p.add_argument('--isolated', action='store_true', help='Discover only explicit roots; useful for tests')
    p.add_argument('--bindings', type=Path, help='Explicit name -> existing directory choices')
    p.add_argument('--state', type=Path)
    p.add_argument('--apply', action='store_true')
    p.add_argument('--verify-bundle', action='store_true')
    p.add_argument('--report', type=Path)
    args = p.parse_args()
    try:
        data = manifest(); verify_bundle(data)
        if args.verify_bundle:
            result = {'status': 'passed', 'profile': data['profile'], 'skills': len(data['skills'])}
        else:
            target = args.root.expanduser().resolve()
            roots = discovery_roots(target, args.scan_root, args.isolated)
            bindings = json.loads(args.bindings.read_text()) if args.bindings else {}
            plan = build_plan(data, target, roots, bindings)
            state = (args.state or target/'.orchestrator-bundle'/data['profile']).expanduser().resolve()
            result = apply(data, plan, state) if args.apply else {**plan, 'state': str(state)}
        if args.report:
            args.report.parent.mkdir(parents=True, exist_ok=True)
            args.report.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (OSError, RuntimeError, ValueError) as exc:
        print(json.dumps({'status': 'blocked', 'error': str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
