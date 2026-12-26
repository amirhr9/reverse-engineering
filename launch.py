#!/usr/bin/env python3
"""Task-scoped launch across reused skill directories; no global client changes."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--state', type=Path, required=True)
    p.add_argument('--allow-reviewed-existing', action='store_true',
                   help='Use only after inspecting an existing nonmatching adapter')
    p.add_argument('component', choices=['leader', 'reverse', 'skill'])
    p.add_argument('argv', nargs=argparse.REMAINDER)
    args = p.parse_args()
    try:
        state = args.state/'registry.json' if args.state.is_dir() else args.state
        data = json.loads(state.read_text())
        registry = data['skills']
        if not Path(data['view_root']).is_dir():
            raise RuntimeError('Binding view is missing; re-run bootstrap --apply')
        for name, item in registry.items():
            root = Path(item['path'])
            alias = Path(data['view_root'])/name
            if not (root/'SKILL.md').is_file() or not alias.is_symlink() or alias.resolve() != root.resolve():
                raise RuntimeError('An installation/binding moved; rediscover rather than reinstall: ' + name)
            if item['entry_compatible']:
                for rel, expected in item['critical_hashes'].items():
                    value = root/rel
                    if not value.is_file() or hashlib.sha256(value.read_bytes()).hexdigest() != expected:
                        raise RuntimeError('A bound adapter changed; rediscover and review: ' + name)
        argv = args.argv[1:] if args.argv[:1] == ['--'] else args.argv
        if not argv:
            raise RuntimeError('Supply a real component command after --')
        key = {'leader': 'rahbar', 'reverse': 'reverse-orchestrator'}.get(args.component)
        if args.component == 'skill':
            key, *argv = argv
            if key not in registry or not argv:
                raise RuntimeError('Use skill -- NAME RELATIVE_ENTRY ARG...')
            entry, *argv = argv
        else:
            entry = 'scripts/leader.py' if key == 'rahbar' else 'scripts/orchestrate.py'
        item = registry.get(key)
        if item is None:
            raise RuntimeError('Component is not included/bound: ' + key)
        if not item['entry_compatible'] and not args.allow_reviewed_existing:
            raise RuntimeError('Existing adapter differs; inspect it and selectively adapt before enabling: ' + key)
        root = Path(item['path']).resolve(); file = (root/entry).resolve()
        if item['entry_compatible']:
            for rel, expected in item['critical_hashes'].items():
                value = root/rel
                if not value.is_file() or hashlib.sha256(value.read_bytes()).hexdigest() != expected:
                    raise RuntimeError('A bound adapter changed; rediscover and review: ' + key)
        if not file.is_relative_to(root) or not file.is_file():
            raise RuntimeError('Entry must be an existing file inside the selected skill')
        os.environ['RAHBAR_SKILLS_ROOT'] = data['view_root']
        os.environ['REVERSE_SKILLS_ROOT'] = data['view_root']
        if key == 'rahbar':
            # Original rglob does not follow directory aliases. Supply inspected real paths
            # only in this invocation; preserve the original source and resolver checks.
            spec = importlib.util.spec_from_file_location('portable_rahbar', file)
            module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
            module.inventory = lambda: {k: [v['path']] for k, v in registry.items()}
            sys.argv = [str(file), *argv]
            result = module.main()
            print(result if isinstance(result, str) else json.dumps(result, ensure_ascii=False, indent=2))
            if isinstance(result, dict) and result.get('attempt', {}).get('exit_code', 0):
                return 1
            return result if isinstance(result, int) else 0
        return subprocess.call([sys.executable, str(file), *argv])
    except (OSError, RuntimeError, ValueError, KeyError) as exc:
        print(json.dumps({'status': 'blocked', 'error': str(exc)}), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
