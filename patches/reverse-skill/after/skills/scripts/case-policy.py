#!/usr/bin/env python3
"""Enforce recorded scope denials; routing never grants target authorization."""
import argparse
from pathlib import Path
import re
import sys

STATES = {'', 'pending', 'unknown', 'granted', 'denied', 'withdrawn', 'revoked'}
DENIED = {'denied', 'withdrawn', 'revoked'}


def field(text, section, name):
    match = re.search(r'(?ims)^##\s*' + re.escape(section) + r'\s*\r?\n(.*?)(?=^##\s|\Z)', text)
    if not match:
        return ''
    value = re.search(r'(?im)^\s*-\s*' + re.escape(name) + r':\s*(.*?)\s*$', match[1])
    return value[1].strip().lower() if value else ''


def evaluate(text, inputs_only=False):
    statuses = []
    for section in re.finditer(r'(?ims)^##[ \t]+(?:auth|authorization)[ \t]*\r?\n(.*?)(?=^##[ \t]|\Z)', text):
        statuses += [value.strip().lower() for value in re.findall(r'(?im)^[ \t]*-[ \t]*status:[ \t]*(.*?)[ \t]*$', section[1])]
    if any(value in DENIED for value in statuses):
        return [('scope.authorization_denied', 'Explicit recorded denial or revocation cannot be masked by another status field.')]
    if any(value not in STATES for value in statuses) or len(set(statuses)) > 1:
        return [('scope.authorization_invalid', 'Invalid or conflicting recorded authorization statuses.')]
    status = statuses[0] if statuses else ''
    mode = field(text, 'network_profile', 'mode')
    if status not in STATES:
        return [('scope.authorization_invalid', 'Unsupported recorded authorization status.')]
    if status in DENIED:
        return [('scope.authorization_denied', 'Recorded target authorization is denied, withdrawn or revoked; stop target operations.')]
    if not inputs_only and mode and mode != 'offline' and status != 'granted':
        return [('scope.authorization_required', 'Record established authorization for the scoped network/lab target before target operations. Routing or naming a target is not authorization.')]
    return []


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case-root', type=Path)
    parser.add_argument('--inputs-only', action='store_true', help='Validate read-only routing metadata; never enables target operations.')
    parser.add_argument('--read-status', action='store_true')
    parser.add_argument('--status', help='Validate an explicit initialization status.')
    args = parser.parse_args()
    issues = []
    if args.status is not None:
        status = args.status.strip().lower()
        if status not in STATES or status in DENIED:
            issues = [('scope.authorization_denied', 'Cannot initialize an executable case with a denied, withdrawn, revoked or invalid authorization status.')]
    if args.case_root is not None:
        scope = args.case_root/'scope.md'
        if scope.is_file():
            scope_text = scope.read_text(encoding='utf-8-sig')
            issues += evaluate(scope_text, args.inputs_only or args.read_status)
            if args.read_status and not issues:
                print(field(scope_text, 'auth', 'status') or field(scope_text, 'authorization', 'status'))
        else:
            issues += [('scope.missing', 'scope.md is missing.')]
    for code, message in issues:
        print(f'{code}: {message}', file=sys.stderr)
    return 2 if issues else 0


if __name__ == '__main__':
    raise SystemExit(main())
