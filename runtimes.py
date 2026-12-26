#!/usr/bin/env python3
"""Plan or restore selected runtimes; never allocate devices, start workers or call models."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

BUNDLE = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def core_source_ready(root, name):
    meta = json.loads((root/'references/upstream.json').read_text())
    base = Path.home()/'.cache/independent-skills'/name/'source'
    for marker in base.glob('*/.restored'):
        if marker.read_text().strip() == meta.get('bundle_sha256') and (marker.parent/meta['entry']).is_file():
            return True
    return False


def inspect(name, item):
    root = Path(item['path']); home = Path.home()
    cache = home/'.cache/independent-skills'/name
    occupied = []
    if name in ('agent-skills','ponytail','task-observer','reverse-skill'):
        ready = core_source_ready(root, name)
        meta = json.loads((root/'references/upstream.json').read_text())
        occupied = [cache/'source'/(meta['commit']+'-'+meta['bundle_sha256'][:16])]
        command = [sys.executable, str(root/'scripts/tool.py'), 'source']
    elif name == 'gsd-core':
        m = json.loads((root/'references/upstream.json').read_text())
        base = Path(os.environ.get('XDG_CACHE_HOME', str(home/'.cache')))/'gsd-work'/m['version']
        ready = (base/'package/gsd-core/bin/gsd-tools.cjs').is_file() and (base/'work-install.json').is_file()
        occupied = [base]
        command = [sys.executable,str(root/'scripts/gsd.py'),'prepare']
    elif name == 'apktool':
        # Pins are manifest data, not imported executable code.
        pin = json.loads((BUNDLE/'manifest.json').read_text())['tools']['apktool']
        jar = Path(os.environ.get('XDG_DATA_HOME',str(home/'.local/share')))/'apktool'/('apktool_'+pin['version']+'.jar')
        ready = bool(shutil.which('java')) and digest(jar) == pin['sha256']
        occupied = [jar]
        command = [sys.executable,str(root/'scripts/apktool.py'),'--version']
    elif name in ('graphify','headroom'):
        m = json.loads((root/'references/upstream.json').read_text())
        package = 'graphifyy' if name == 'graphify' else 'headroom-ai'
        version = m['python_requirement'].split('==')[-1]
        py = cache/'venv/bin/python'
        ready = False
        occupied = [cache/'venv']
        if py.is_file() and (cache/'venv/bin'/name).is_file():
            test = subprocess.run([str(py),'-c','import importlib.metadata as m; print(m.version('+repr(package)+'))'],capture_output=True,text=True,timeout=15)
            ready = test.returncode == 0 and test.stdout.strip() == version
        command = [sys.executable,str(root/'scripts/tool.py'),'doctor']
    elif name == 'claude-mem':
        p = cache/'npm/node_modules/claude-mem/package.json'
        ready = p.is_file() and json.loads(p.read_text()).get('version') == '13.34.2'
        occupied = [cache/'npm/node_modules']
        command = [sys.executable,str(root/'scripts/tool.py'),'doctor']
    elif name == 'omniroute':
        p = cache/'npm/node_modules/omniroute/package.json'
        ready = p.is_file() and json.loads(p.read_text()).get('version') == '3.8.51'
        occupied = [cache/'npm/node_modules']
        command = [sys.executable,str(root/'scripts/gateway.py'),'prepare']
    elif name == 'artemis-android':
        base = Path(os.environ.get('ARTEMIS_WORK_HOME',str(home/'.local/share/artemis-work')))
        p = base/'installation.json'
        ready = (p.is_file() and json.loads(p.read_text()).get('commit') == '351ca8422f7b5b54e80a9c1ce03a222e02415b6b'
                 and (base/'runtime/.venv/bin/python').is_file()
                 and (base/'runtime/apps/showcase_ui/dist/frontend/browser/index.html').is_file())
        command = [sys.executable,str(root/'scripts/install.py')]
        occupied = [base/'runtime', p]
    elif name == 'rea':
        entry = root/'backends/rea/scripts/rea.py'
        test = subprocess.run([sys.executable,str(entry),'doctor'],capture_output=True,text=True,timeout=60)
        data = json.loads(test.stdout) if test.returncode == 0 else {}
        ready = bool(data.get('runtime_ready') and data.get('jadx_cached_verified') and data.get('jdk_compiler_ready'))
        command = [sys.executable,str(entry),'install','--android']
        base = Path(os.environ.get('REA_DATA_ROOT') or Path(os.environ.get('XDG_DATA_HOME',str(home/'.local/share')))/'rea-work')
        version = json.loads((BUNDLE/'manifest.json').read_text())['tools']['rea']['version']
        occupied = [base/version/'node_modules'] if not data.get('runtime_ready') else []
        conflict = not ready and any(p.exists() for p in occupied)
        action = 'reuse' if ready else 'preserve-conflict' if conflict else 'restore'
        if not data.get('jdk_compiler_ready'):
            action = 'blocked-prerequisite'
        return {'name':name,'ready':ready,'action':action,'command':command,
                'analysis_ready':data.get('android_analysis_ready',False),
                'note':'Installed software is separate from owned-process/analysis readiness. Existing incompatible runtimes are preserved; a full JDK is an external prerequisite.'}
    elif name == 'android-test':
        # The complete platform kit is a separate artifact; never substitute unpinned latest.
        return {'name':name,'ready':False,'action':'inspect-external-prerequisites',
                'command':None,'note':'Use its runtime.md and sdk-packages.json. Reuse existing ADB/agent-device, or restore the exact work kit. No device allocation is performed here.'}
    elif name in ('rahbar','reverse-orchestrator','awesome-hacking'):
        return {'name':name,'ready':True,'action':'no-separate-daemon','command':None}
    else:
        raise RuntimeError('Unknown runtime: '+name)
    conflict = not ready and any(p.exists() for p in occupied)
    return {'name':name,'ready':ready,'action':'reuse' if ready else 'preserve-conflict' if conflict else 'restore','command':command,
            'note':'Existing incompatible or incomplete runtime paths are preserved for review; no automatic reinstall or upgrade.' if conflict else None}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--state',type=Path,required=True)
    p.add_argument('--only',required=True,help='Explicit comma-separated skill/runtime names; use rea for the embedded backend')
    p.add_argument('--apply',action='store_true')
    p.add_argument('--seconds',type=int,default=600)
    args = p.parse_args()
    try:
        file = args.state/'registry.json' if args.state.is_dir() else args.state
        registry = json.loads(file.read_text())
        os.environ['REVERSE_SKILLS_ROOT'] = registry['view_root']
        os.environ['RAHBAR_SKILLS_ROOT'] = registry['view_root']
        rows = []
        for name in dict.fromkeys(args.only.split(',')):
            key = 'reverse-orchestrator' if name == 'rea' else name
            if key not in registry['skills']:
                raise RuntimeError('Not bound in this profile: '+name)
            item = registry['skills'][key]
            if not item['entry_compatible']:
                raise RuntimeError('Review the existing different adapter first: '+name)
            for rel, expected in item['critical_hashes'].items():
                if digest(Path(item['path'])/rel) != expected:
                    raise RuntimeError('Bound adapter changed: '+name)
            row = inspect(name,item)
            if args.apply and row['action'] == 'restore':
                result = subprocess.run(row['command'],capture_output=True,text=True,timeout=args.seconds)
                # Do not reproduce arbitrary runtime logs in the installation report.
                row['exit_code'] = result.returncode
                if result.returncode:
                    row['next_action'] = 'Inspect this adapter and reproduce the bounded command locally; credentials are not installation artifacts'
                else:
                    row['after'] = inspect(name,item)
                row['restored'] = result.returncode == 0 and row.get('after',{}).get('ready') is True
                if result.returncode == 0 and not row['restored']:
                    row['next_action'] = 'Command exited successfully but the pinned runtime is not ready; inspect without declaring restoration successful'
            rows.append(row)
        print(json.dumps({'mode':'apply' if args.apply else 'plan','rows':rows,
                          'device_allocated':False,'model_called':False,'background_service_started':False},indent=2))
        return int(any(r.get('exit_code',0) != 0 or r.get('restored') is False or
                       (args.apply and r['action'] in ('preserve-conflict','blocked-prerequisite')) for r in rows))
    except (OSError,RuntimeError,ValueError,subprocess.SubprocessError) as exc:
        print(json.dumps({'status':'blocked','error':str(exc)}),file=sys.stderr);return 1


if __name__ == '__main__':
    raise SystemExit(main())
