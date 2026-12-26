#!/usr/bin/env python3
"""Apply the exact reviewed Reverse Skill delta; skip patched files and reject unknown changes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def safe(root, rel):
    path = Path(rel)
    if path.is_absolute() or '..' in path.parts:
        raise RuntimeError('Unsafe patch path')
    value = root
    for part in path.parts:
        value = value/part
        if value.is_symlink():
            raise RuntimeError('Patch refuses symlink targets: ' + str(value))
    if not value.resolve().is_relative_to(root.resolve()):
        raise RuntimeError('Patch path escapes the source')
    return value


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-root', type=Path, required=True)
    p.add_argument('--apply', action='store_true')
    p.add_argument('--report', type=Path)
    args = p.parse_args()
    try:
        source = args.source_root.expanduser().resolve()
        if not source.is_dir():
            raise RuntimeError('Supply an extracted upstream source directory')
        manifest = json.loads((ROOT/'patches/reverse-skill/delta.json').read_text())
        pending, skipped, conflicts = [], [], []
        for item in manifest['changes']:
            target = safe(source, item['path'])
            after = safe(ROOT/'patches/reverse-skill/after', item['path'])
            if sha(after) != item['after_sha256']:
                raise RuntimeError('Patch payload was altered: ' + item['path'])
            observed = sha(target)
            if observed == item['after_sha256']:
                skipped.append(item['path'])
            elif observed == item['before_sha256'] and (not target.exists() or target.is_file()):
                pending.append(item)
            else:
                conflicts.append({'path': item['path'], 'observed_sha256': observed})
        result = {'schema': 1, 'base_commit': manifest['base_commit'], 'mode': 'plan',
                  'already_applied': skipped, 'pending': [x['path'] for x in pending],
                  'conflicts': conflicts, 'host_controls_changed': False,
                  'explicit_scope_denials_preserved': True}
        if args.apply and conflicts:
            raise RuntimeError('Unknown source edits detected; no patches applied. Inspect the dry-run report and merge only the reviewed semantics.')
        if args.apply and pending:
            backup = source/'.orchestrator-patch-backups'/str(time.time_ns())
            backup.mkdir(parents=True)
            written = []
            try:
                for item in pending:
                    target = safe(source, item['path']); after = ROOT/'patches/reverse-skill/after'/item['path']
                    if sha(target) != item['before_sha256']:
                        raise RuntimeError('Target changed during patch: ' + item['path'])
                    saved = backup/item['path']; saved.parent.mkdir(parents=True, exist_ok=True)
                    if target.is_file():
                        shutil.copy2(target, saved)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    fd, temp = tempfile.mkstemp(prefix='.scope-patch-', dir=target.parent)
                    with os.fdopen(fd, 'wb') as out:
                        out.write(after.read_bytes())
                    os.chmod(temp, item['mode'] & 0o777)
                    os.replace(temp, target); written.append(item)
                for item in pending:
                    if sha(source/item['path']) != item['after_sha256']:
                        raise RuntimeError('Patch readback failed')
            except Exception:
                for item in reversed(written):
                    target = source/item['path']; saved = backup/item['path']
                    if sha(target) != item['after_sha256']:
                        continue  # Preserve a concurrent user modification.
                    if saved.exists():
                        shutil.copy2(saved, target)
                    else:
                        target.unlink()
                raise
            result.update(mode='applied', backup=str(backup), applied=len(pending))
        elif args.apply:
            result.update(mode='already-applied', applied=0)
        if args.report:
            args.report.parent.mkdir(parents=True, exist_ok=True)
            args.report.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1 if conflicts else 0
    except (OSError, RuntimeError, ValueError) as exc:
        print(json.dumps({'status': 'blocked', 'error': str(exc)}), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
