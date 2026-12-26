#!/usr/bin/env python3
"""Delegate Apktool to the single installed Work skill; never install another copy."""
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys


def registry():
    configured = os.environ.get('REVERSE_SKILLS_ROOT')
    if configured:
        return Path(configured).expanduser()
    return Path(os.environ.get('CODEX_HOME', Path.home() / '.codex')) / 'skills/remote-skills'


def resolve():
    matches = []
    for file in registry().glob('*/SKILL.md'):
        text = file.read_text(encoding='utf-8-sig')
        front = text.split('---', 2)[1] if text.startswith('---') else ''
        if re.search(r'^name:\s*[\"\']?apktool[\"\']?\s*$', front, re.M):
            matches.append(file.parent / 'scripts/apktool.py')
    if len(matches) != 1 or not matches[0].is_file():
        raise RuntimeError(f'Expected one installed apktool skill with scripts/apktool.py in {registry()}; found {len(matches)}. Restore that skill; no legacy installer fallback is used.')
    return matches[0].resolve()


def status(launcher):
    spec = importlib.util.spec_from_file_location('shared_apktool_provider', launcher)
    provider = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(provider)
    jar = Path(os.environ.get('XDG_DATA_HOME') or Path.home() / '.local/share') / 'apktool' / f'apktool_{provider.VERSION}.jar'
    java = shutil.which('java')
    verified = provider.verified(jar)
    return {'provider': 'apktool', 'launcher': str(launcher), 'version': provider.VERSION,
            'jar': str(jar), 'java': java, 'checksum_verified': verified,
            'ready': bool(java and verified), 'legacy_fallback': False}


def main():
    try:
        launcher = resolve()
        args = sys.argv[1:]
        if args == ['--shared-resolve']:
            print(launcher)
            return 0
        if args == ['--shared-status']:
            print(json.dumps(status(launcher), indent=2))
            return 0
        if args == ['--shared-probe']:
            info = status(launcher)
            if info['ready']:
                print(info['version'])
                return 0
            print('Shared Apktool is not ready; run the shared launcher --version to restore it.', file=sys.stderr)
            return 1
        return subprocess.call([sys.executable, str(launcher), *args])
    except (RuntimeError, OSError) as error:
        print(f'Shared Apktool: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
