#!/usr/bin/env python3
"""Local KVM Docker-Android fallback; never allocates a Limrun device."""
import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(os.getenv('DOCKER_ANDROID_HOME', str(Path.home()/'.local/share/docker-android'))).resolve()
PROJECT = 'android-test-fallback'
NAME = 'android-test-docker'
OWNER = 'io.android-test.owner'
SERIAL = '127.0.0.1:15555'
SESSION = 'android-test-docker'

def env():
    result = os.environ.copy()
    android_root = Path(os.getenv('ANDROID_TEST_HOME', str(Path.home()/'.local/share/android-test')))
    result['PATH'] = os.pathsep.join([os.getenv('ANDROID_TEST_BIN_DIR', str(Path.home()/'.local/bin')), str(android_root/'sdk/platform-tools'), result.get('PATH', '')])
    result['AGENT_DEVICE_STATE_DIR'] = str(ROOT/'agent-state')
    result['AGENT_DEVICE_SESSION'] = SESSION
    for key in list(result):
        if key.startswith(('LIMRUN_', 'LIM_ANDROID_', 'LIM_API_')):
            result.pop(key)
    return result

def run(args, timeout=30, check=True):
    r = subprocess.run([str(x) for x in args], env=env(), capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
    if check and r.returncode:
        raise RuntimeError(f'{args[0]} failed: {(r.stderr or r.stdout)[-2000:]}')
    return r

def binary(name):
    p = shutil.which(name, path=env()['PATH'])
    if not p: raise RuntimeError(f'{name} is missing; restore prerequisites first.')
    return p

def setup():
    ROOT.mkdir(parents=True, exist_ok=True)
    pin = ROOT/'manifest.json'
    if not pin.exists():
        source = Path(__file__).resolve().parent.parent/'references/docker-android-pins.json'
        if not source.exists(): raise RuntimeError('Docker-Android manifest missing; restore the saved kit.')
        shutil.copy2(source, pin)
    image = json.loads(pin.read_text(encoding='utf-8'))['image']['image']
    spec = {'services': {'android': {
        'image': image, 'platform': 'linux/amd64', 'container_name': NAME,
        'labels': {OWNER: PROJECT}, 'devices': ['/dev/kvm:/dev/kvm'],
        'ports': ['127.0.0.1:15555:5555', '127.0.0.1:16080:6080'],
        'environment': {'EMULATOR_DEVICE': 'Samsung Galaxy S10', 'WEB_VNC': 'true'},
        'volumes': ['android-data:/home/androidusr'], 'shm_size': '2gb', 'restart': 'no'
    }}, 'volumes': {'android-data': {}}}
    path = ROOT/'compose.json'
    path.write_text(json.dumps(spec, indent=2)+'\n')
    return path

def docker(*args, **kw):
    return run([binary('docker'), *args], **kw)

def compose(*args, **kw):
    return docker('compose', '-p', PROJECT, '-f', setup(), *args, **kw)

def local_endpoint():
    # Docker context overrides DOCKER_HOST, including when both are set.
    context = os.getenv('DOCKER_CONTEXT')
    if context:
        r = docker('context', 'inspect', context, check=False)
    elif os.getenv('DOCKER_HOST'):
        return os.environ['DOCKER_HOST'].startswith('unix://')
    else:
        r = docker('context', 'inspect', check=False)
    if r.returncode: return False
    endpoint = json.loads(r.stdout)[0]['Endpoints']['docker']['Host']
    return endpoint.startswith('unix://')

def owned():
    if not local_endpoint(): raise RuntimeError('Run the adapter on its local Unix Docker host; remote contexts are unsupported.')
    r = docker('container', 'inspect', NAME, check=False)
    if r.returncode: return None
    item = json.loads(r.stdout)[0]
    labels = item['Config'].get('Labels') or {}
    pin = json.loads((ROOT/'manifest.json').read_text(encoding='utf-8'))['image']['image']
    if labels.get(OWNER) != PROJECT or labels.get('com.docker.compose.project') != PROJECT or item['Config']['Image'] != pin:
        raise RuntimeError('Container name belongs to another deployment; refusing to use or stop it.')
    return item

def adb(*args, **kw):
    options = list(args)
    if options[:1] == ['shell']: options.insert(1, '-n')
    return run([binary('adb'), '-s', SERIAL, *options], **kw)

def doctor():
    setup()
    report = {'backend': 'docker-android', 'platform': platform.system(), 'architecture': platform.machine(),
              'kvm_present': Path('/dev/kvm').exists(), 'kvm_access': os.access('/dev/kvm', os.R_OK|os.W_OK),
              'docker_cli': shutil.which('docker', path=env()['PATH']), 'adb': shutil.which('adb', path=env()['PATH']),
              'agent_device': shutil.which('agent-device', path=env()['PATH']), 'docker_daemon_ready': False,
              'local_docker_endpoint': False, 'managed_device_booted': False, 'app_test_performed': False,
              'image_cached': False, 'ready_for_app_test': False, 'blockers': []}
    if report['docker_cli']:
        try:
            report['local_docker_endpoint'] = local_endpoint()
            if report['local_docker_endpoint']:
                info = docker('info', '--format', '{{json .ServerVersion}}', timeout=15, check=False)
                report['docker_daemon_ready'] = info.returncode == 0
                if info.returncode: report['daemon_error'] = (info.stderr or info.stdout)[-1200:]
                if report['docker_daemon_ready']:
                    image = json.loads((ROOT/'manifest.json').read_text(encoding='utf-8'))['image']['image']
                    report['image_cached'] = docker('image', 'inspect', image, check=False).returncode == 0
                    item = owned()
                    if item and item['State']['Running']:
                        run([binary('adb'), 'connect', SERIAL], check=False)
                        report['managed_device_booted'] = adb('shell', 'getprop', 'sys.boot_completed', timeout=10, check=False).stdout.strip() == '1'
        except (RuntimeError, subprocess.TimeoutExpired, ValueError, KeyError) as exc:
            report['daemon_error'] = str(exc)
    for ok, reason in [(report['platform']=='Linux' and report['architecture']=='x86_64', 'Linux x86_64 host required'),
                       (report['kvm_access'], 'Accessible /dev/kvm required on this host'),
                       (report['local_docker_endpoint'], 'Local Unix Docker endpoint required; run this kit on the Docker host'),
                       (report['docker_daemon_ready'], 'Docker daemon unavailable'),
                       (report['adb'], 'ADB missing'), (report['agent_device'], 'agent-device missing')]:
        if not ok: report['blockers'].append(reason)
    report['ready_for_app_test'] = not report['blockers'] and report['managed_device_booted']
    return report

def start(timeout=420):
    setup()
    with (ROOT/'start.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        d = doctor()
        if d['blockers']: raise RuntimeError('; '.join(d['blockers']))
        if d['managed_device_booted']: return {'status': 'already_booted', 'serial': SERIAL}
        item = owned()
        if not item or not item['State']['Running']:
            compose('pull', timeout=1800)
            compose('up', '-d', timeout=120)
        started = time.monotonic()
        while time.monotonic()-started < timeout:
            item = owned()
            if not item or not item['State']['Running']: raise RuntimeError('Managed container exited; inspect docker-android-test logs.')
            run([binary('adb'), 'connect', SERIAL], check=False)
            if adb('shell', 'getprop', 'sys.boot_completed', timeout=10, check=False).stdout.strip() == '1':
                return {'status': 'booted', 'serial': SERIAL, 'boot_wait_seconds': round(time.monotonic()-started, 2)}
            time.sleep(2)
        raise RuntimeError('Boot timed out; app testing has NOT occurred. Container retained for diagnosis; stop explicitly.')

def agent(args, check=True, timeout=180):
    if any(x in args for x in ('--serial', '--platform', '--device', '--udid', '--session')):
        raise RuntimeError('Docker adapter owns target and session flags; do not override them.')
    return run([binary('agent-device'), *args, '--platform', 'android', '--serial', SERIAL, '--session', SESSION], check=check, timeout=timeout)

def smoke(apk, out, expect):
    out = Path(out).resolve(); out.mkdir(parents=True, exist_ok=True)
    result = {'backend': 'docker-android', 'status': 'blocked', 'app_test_performed': False, 'checks': [],
              'scope': 'APK launch, process, UI capture and optional text assertion; not full functional coverage'}
    active = False
    try:
        result['target'] = start(); active = True
        # Read-only inspection from the existing Android skill; no Limrun allocation.
        from android_test import inspect_apk
        details = inspect_apk(apk); result['apk'] = details
        package = details.get('package')
        if not package or details.get('has_launchable_activity') is False: raise RuntimeError('APK requires verified package and launchable activity.')
        api = adb('shell', 'getprop', 'ro.build.version.sdk').stdout.strip()
        abis = adb('shell', 'getprop', 'ro.product.cpu.abilist').stdout.strip().split(',')
        result.update(device_api=api, device_abis=abis)
        if not api.isdigit() or not str(details.get('min_sdk','')).isdigit(): raise RuntimeError('API compatibility could not be verified.')
        if int(details['min_sdk'])>int(api) or (details['native_abis'] and not set(abis).intersection(details['native_abis'])): raise RuntimeError('APK/API/ABI incompatibility.')
        adb('logcat', '-c')
        r = adb('install', '-r', str(Path(apk).resolve()), timeout=240, check=False)
        (out/'install.txt').write_text(r.stdout+r.stderr, encoding='utf-8')
        result['checks'].append({'name': 'install', 'passed': r.returncode == 0})
        if r.returncode: raise RuntimeError('APK installation failed.')
        result['app_test_performed'] = True
        commands = [('open', ['open', package, '--relaunch', '--timeout', '180000', '--json'])]
        if details.get('launchable_activity'): commands[0][1].extend(['--activity', package+'/'+details['launchable_activity']])
        if expect: commands.append(('assert-text', ['wait', 'text', expect, '30000', '--json']))
        commands.extend([('snapshot', ['snapshot', '-i', '--json']), ('screenshot', ['screenshot', str(out/'screen.png'), '--json'])])
        for name, args in commands:
            r = agent(args, check=False); (out/f'{name}.txt').write_text(r.stdout+r.stderr, encoding='utf-8')
            result['checks'].append({'name': name, 'passed': r.returncode == 0})
            if r.returncode: raise RuntimeError(f'{name} failed.')
            if name == 'snapshot' and json.loads(r.stdout).get('data', {}).get('androidSnapshot', {}).get('systemSurfaceOnly', False): raise RuntimeError('System surface obscures app UI.')
        pid = adb('shell', 'pidof', package, check=False).stdout.strip()
        result['checks'].append({'name': 'process-running', 'passed': bool(pid)})
        if not pid: raise RuntimeError('App process exited.')
        result['status'] = 'launch_and_capture_passed'
    except (RuntimeError, OSError, ValueError, zipfile.BadZipFile, subprocess.TimeoutExpired) as exc:
        result['error'] = str(exc)
        if result['app_test_performed']: result['status'] = 'failed'
    finally:
        if active:
            for name, operation in [('logcat', lambda: adb('logcat', '-d', '-t', '1500', check=False)), ('close', lambda: agent(['close'], check=False))]:
                try:
                    r = operation(); (out/f'{name}.txt').write_text(r.stdout+r.stderr, encoding='utf-8')
                except (RuntimeError, subprocess.TimeoutExpired) as exc: (out/f'{name}.txt').write_text(str(exc))
        (out/'result.json').write_text(json.dumps(result, indent=2)+'\n')
    return result

def main():
    p = argparse.ArgumentParser(description=__doc__); sub = p.add_subparsers(dest='command', required=True)
    for cmd in ['doctor', 'config', 'stop', 'logs']: sub.add_parser(cmd)
    q = sub.add_parser('start'); q.add_argument('--timeout', type=int, default=420)
    q = sub.add_parser('ad'); q.add_argument('args', nargs=argparse.REMAINDER)
    q = sub.add_parser('smoke'); q.add_argument('apk'); q.add_argument('--out', required=True); q.add_argument('--expect-text')
    a = p.parse_args(); setup()
    if a.command == 'doctor': result = doctor()
    elif a.command == 'config': result = json.loads(compose('config', '--format', 'json').stdout)
    elif a.command == 'start': result = start(a.timeout)
    elif a.command == 'smoke': result = smoke(a.apk, a.out, a.expect_text)
    elif a.command == 'stop':
        item = owned()
        close_error = None
        if item:
            try:
                r = agent(['close'], check=False, timeout=30)
                if r.returncode: close_error = (r.stderr or r.stdout)[-1000:]
            except (RuntimeError, OSError, subprocess.TimeoutExpired) as exc:
                close_error = str(exc)
            docker('stop', '-t', '30', item['Id'], timeout=60)
            run([binary('adb'), 'disconnect', SERIAL], check=False)
        result = {'stopped': bool(item), 'data_volume_retained': True}
        if close_error: result['session_close_error'] = close_error
    elif a.command == 'logs':
        if not owned(): raise RuntimeError('Owned container absent.')
        print(docker('logs', '--tail', '300', NAME, check=False).stdout); return 0
    else:
        args = a.args[1:] if a.args[:1] == ['--'] else a.args
        if not args: raise RuntimeError('ad requires an agent-device command.')
        if args[0] in ('connect', 'disconnect', 'mcp'):
            raise RuntimeError('Use local start/stop and CLI app commands; cloud provider and MCP routing are not supported by this adapter.')
        if args[0] == 'help' or args[0].startswith('-'):
            r = run([binary('agent-device'), *args], check=False)
        else:
            if args[0] not in ('close', 'artifacts'): start()
            elif not owned(): raise RuntimeError('Owned container absent.')
            r = agent(args, check=False)
        print(r.stdout, end=''); print(r.stderr, end='', file=sys.stderr); return r.returncode
    print(json.dumps(result, indent=2))
    return 2 if a.command == 'smoke' and result['status'] != 'launch_and_capture_passed' else 0

if __name__ == '__main__':
    try: sys.exit(main())
    except (RuntimeError, OSError, ValueError, zipfile.BadZipFile, subprocess.TimeoutExpired) as exc:
        print(f'Docker-Android blocked: {exc}', file=sys.stderr); sys.exit(2)
