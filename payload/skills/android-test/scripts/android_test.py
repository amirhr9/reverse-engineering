#!/usr/bin/env python3
"""Prepare a managed Android target and delegate app operations to agent-device."""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile
import limrun_adb
from pathlib import Path

ROOT = Path(os.environ.get('ANDROID_TEST_HOME', str(Path.home()/'.local/share/android-test'))).resolve()
SDK = Path(os.environ.get('ANDROID_SDK_ROOT', str(ROOT/'sdk'))).resolve()
AVDS = ROOT/'avd'
AVD = 'Work_Android_30'
PORT = 5560
SERIAL = f'emulator-{PORT}'
STATE = ROOT/'agent-state'
REMOTE_SESSION = 'android-test-limrun'

def limrun_key():
    key=os.getenv('LIMRUN_API_KEY') or os.getenv('LIM_API_KEY')
    if key: return key
    # Read only the official CLI's private user config, never project .env files.
    path=Path.home()/'.lim/config.yaml'
    if not path.exists(): return None
    try:
        import yaml
    except ImportError: return None
    try:
        data=yaml.safe_load(path.read_text(encoding='utf-8')) or {}
        if not isinstance(data,dict): return None
        key=data.get('api-key')
        return key if isinstance(key,str) and key else None
    except (OSError,yaml.YAMLError): return None

def environment():
    env = os.environ.copy()
    entries = [str(SDK/'platform-tools'), str(SDK/'emulator'), str(SDK/'cmdline-tools/12.0/bin'), str(Path.home()/'.local/share/agent-device-work/android/platform-tools'), str(Path.home()/'.local/bin')]
    env.update(PATH=os.pathsep.join(entries+[env.get('PATH','')]), ANDROID_HOME=str(SDK), ANDROID_SDK_ROOT=str(SDK), ANDROID_AVD_HOME=str(AVDS), AGENT_DEVICE_STATE_DIR=str(STATE))
    key=limrun_key()
    if key:
        env['LIMRUN_API_KEY']=key
        env['LIM_API_KEY']=key
    if config().get('backend','local')=='limrun':
        env['AGENT_DEVICE_STATE_DIR']=str(ROOT/'limrun-adb-agent-state')
        env['AGENT_DEVICE_SESSION']=REMOTE_SESSION
    native=ROOT/'native/usr/lib/x86_64-linux-gnu'
    env['LD_LIBRARY_PATH']=os.pathsep.join([str(native),env.get('LD_LIBRARY_PATH','')])
    return env

def executable(name):
    return shutil.which(name, path=environment()['PATH'])

def run(args, timeout=60, check=True):
    result=subprocess.run([str(a) for a in args],env=environment(),stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=timeout)
    if check and result.returncode:
        raise RuntimeError(f'{Path(str(args[0])).name} failed ({result.returncode}): {(result.stderr or result.stdout)[-1800:]}')
    return result

def adb(*args, timeout=30, check=True):
    binary=executable('adb')
    if not binary: raise RuntimeError('ADB is missing. Run bootstrap.py first.')
    options=list(args)
    if options[:1]==['shell']: options.insert(1,'-n')
    serial=limrun_adb.ensure(sys.modules[__name__]) if config().get('backend','local')=='limrun' else SERIAL
    return run([binary,'-s',serial,*options],timeout=timeout,check=check)

def ready():
    try:
        namespace=(os.stat('/proc/self/ns/net').st_ino if os.name=='posix' and Path('/proc/self/ns/net').exists() else 'windows')
        cache=ROOT/'ready-cache.json'
        state=json.loads(cache.read_text(encoding='utf-8')) if cache.exists() else {}
        if adb('emu','avd','name',timeout=5,check=False).stdout.splitlines()[0]!=AVD: return False
        if state.get('network_namespace')==namespace and time.time()-state.get('checked_at',0)<600:
            return adb('get-state',timeout=5,check=False).stdout.strip()=='device'
        if adb('shell','getprop','sys.boot_completed',timeout=30,check=False).stdout.strip()!='1': return False
        cache.write_text(json.dumps({'network_namespace':namespace,'checked_at':time.time()}))
        return True
    except (RuntimeError,subprocess.TimeoutExpired,IndexError): return False

def config():
    path=ROOT/'config.json'
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}

def doctor():
    if config().get('backend','local')=='limrun':
        names=('LIM_ANDROID_INSTANCE_URL','LIM_ANDROID_INSTANCE_TOKEN','LIM_ANDROID_INSTANCE_ADB_URL')
        present=[bool(os.getenv(n)) for n in names]
        key=bool(limrun_key())
        return {'backend':'limrun','transport':'official-lim-adb','agent_device':executable('agent-device'),'lim_cli':executable('lim'),'org_key_present':key,'instance_credentials_complete':all(present),'instance_credentials_partial':any(present) and not all(present),'external_instance_supported':False,'credentials_available':key and not any(present),'hard_timeout_seconds':config().get('limrun_hard_seconds',300),'inactivity_timeout_seconds':120,'connection_verification':'Run android-test prepare; this doctor does not authenticate or allocate a device.','ready_for_app_test':False,'app_test_performed':False}
    emulator=SDK/('emulator/emulator.exe' if os.name=='nt' else 'emulator/emulator')
    kvm=os.access('/dev/kvm',os.R_OK|os.W_OK) if os.name=='posix' else False
    report={'agent_device':executable('agent-device'), 'adb':executable('adb'), 'java':executable('java'), 'sdk':str(SDK), 'emulator_installed':emulator.is_file(), 'kvm_access':kvm, 'avd_configured':(AVDS/f'{AVD}.ini').exists(), 'managed_device':SERIAL, 'managed_device_booted':ready(), 'backend':config().get('backend','local'), 'software_emulation_allowed':config().get('allow_software',False), 'limrun_credentials_present':bool(os.getenv('LIMRUN_API_KEY'))}
    if emulator.is_file():
        r=run([emulator,'-accel-check'],check=False)
        report['acceleration_check']={'returncode':r.returncode,'output':r.stdout.strip()}
    report['ready_for_app_test']=report['managed_device_booted'] and bool(report['agent_device'])
    return report

def prepare(timeout=420):
    ROOT.mkdir(parents=True,exist_ok=True)
    with (ROOT/'prepare.lock').open('a',encoding='utf-8') as lock:
        if os.name=='posix':
            import fcntl
            fcntl.flock(lock,fcntl.LOCK_EX)
        elif os.name=='nt':
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(),msvcrt.LK_LOCK,1)
        return _prepare(timeout)

def _prepare(timeout=420):
    ROOT.mkdir(parents=True,exist_ok=True)
    cfg=config()
    if cfg.get('backend','local')=='limrun':
        marker=ROOT/'remote-connected.json'
        ns=(os.stat('/proc/self/ns/net').st_ino if os.name=='posix' and Path('/proc/self/ns/net').exists() else 'windows')
        saved=json.loads(marker.read_text(encoding='utf-8')) if marker.exists() else {}
        external=any(os.getenv(n) for n in ('LIM_ANDROID_INSTANCE_URL','LIM_ANDROID_INSTANCE_TOKEN','LIM_ANDROID_INSTANCE_ADB_URL'))
        if not external and limrun_key() and saved.get('network_namespace')==ns and time.time()-saved.get('checked_at',0)<600:
            return {'backend':'limrun','status':'connection_verified','transport':'official-lim-adb','instance_allocated_by_prepare':False,'app_test_performed':False}
        result=limrun_adb.preflight(sys.modules[__name__])
        marker.write_text(json.dumps({'network_namespace':ns,'checked_at':time.time()}))
        return result
    if ready():
        warm_helpers()
        return {'backend':'local','serial':SERIAL,'status':'already_booted'}
    emulator=SDK/'emulator/emulator'
    if not emulator.exists() or not (AVDS/f'{AVD}.ini').exists():
        raise RuntimeError('Android SDK/AVD is missing. Run bootstrap.py before prepare.')
    kvm=os.access('/dev/kvm',os.R_OK|os.W_OK)
    if not kvm and not cfg.get('allow_software',False):
        raise RuntimeError('KVM is unavailable. Software emulation requires an explicit bootstrap --allow-software setup; it is slower. A remote device is an alternative.')
    r=run([executable('adb'),'devices'],check=False)
    if any(line.startswith(SERIAL+'\t') for line in r.stdout.splitlines()):
        identity=adb('emu','avd','name',check=False).stdout.splitlines()
        if identity and identity[0]!=AVD:
            raise RuntimeError(f'{SERIAL} belongs to another AVD; do not take over that device. Select a free configured port.')
        # An existing booting process owns this exact serial; wait instead of duplicating it.
        launched=False
    else:
        args=[str(emulator),'-avd',AVD,'-port',str(PORT),'-no-window','-no-audio','-no-boot-anim','-gpu','swiftshader','-memory','2048','-cores','4' if kvm else '2','-camera-back','none','-camera-front','none','-no-snapshot']
        if not kvm: args+=['-accel','off']
        log=ROOT/'emulator.log'
        with log.open('ab') as handle:
            process=subprocess.Popen(args,env=environment(),stdout=handle,stderr=subprocess.STDOUT,start_new_session=(os.name=='posix'))
        (ROOT/'emulator-pid').write_text(str(process.pid))
        launched=True
    start=time.monotonic()
    deadline=start+timeout
    while time.monotonic()<deadline:
        if ready():
            adb('shell','input','keyevent','82',check=False)
            for key in ('window_animation_scale','transition_animation_scale','animator_duration_scale'):
                adb('shell','settings','put','global',key,'0',check=False)
            warm_helpers()
            return {'backend':'local','serial':SERIAL,'status':'booted','acceleration':'kvm' if kvm else 'software','wait_seconds':round(time.monotonic()-start,1)}
        if launched and process.poll() is not None:
            tail=(ROOT/'emulator.log').read_text(errors='replace')[-2500:]
            raise RuntimeError(f'Emulator exited ({process.returncode}): {tail}')
        time.sleep(2)
    raise RuntimeError(f'Android boot did not complete in {timeout}s; inspect {ROOT}/emulator.log. App testing has NOT occurred. The booting process is left available for diagnosis.')

def warm_helpers():
    """Install internal helpers before the upstream CLI's 30s first-install deadline."""
    binary=executable('agent-device')
    if not binary: raise RuntimeError('agent-device is missing.')
    package_root=Path(binary).resolve().parent.parent
    namespace=(os.stat('/proc/self/ns/net').st_ino if os.name=='posix' and Path('/proc/self/ns/net').exists() else 'windows')
    marker=ROOT/'helpers-ready.json'
    saved=json.loads(marker.read_text(encoding='utf-8')) if marker.exists() else {}
    if saved.get('network_namespace')==namespace: return
    helpers=[('snapshot-helper','com.callstack.agentdevice.snapshothelper'),('ime-helper','com.callstack.agentdevice.imehelper')]
    installed=[]
    for folder,package in helpers:
        candidates=list((package_root/'android'/folder/'dist').glob('*.apk'))
        if len(candidates)!=1: raise RuntimeError(f'Expected one bundled {folder} APK in the pinned agent-device package.')
        path=candidates[0]
        presence=adb('shell','pm','path',package,timeout=60,check=False).stdout
        if not presence.startswith('package:'):
            adb('install','-r','--no-streaming',str(path),timeout=240)
        with path.open('rb') as stream: digest=hashlib.file_digest(stream,'sha256').hexdigest()
        installed.append({'package':package,'sha256':digest})
    for key in ('window_animation_scale','transition_animation_scale','animator_duration_scale'):
        adb('shell','settings','put','global',key,'0',timeout=60)
    capture=adb('shell','am','instrument','-w','-e','waitForIdleTimeoutMs','500','-e','waitForIdleQuietMs','100','-e','timeoutMs','10000','-e','maxDepth','128','-e','maxNodes','5000','com.callstack.agentdevice.snapshothelper/.SnapshotInstrumentation',timeout=180)
    (ROOT/'helper-warmup.log').write_text(capture.stdout+capture.stderr, encoding='utf-8')
    # An empty launcher or a closing system dialog can have no stable root. That
    # is a screen result, not a reason to prevent opening the user's target app.
    # Actual smoke/workflow assertions still fail on capture errors.
    marker.write_text(json.dumps({'network_namespace':namespace,'helpers':installed,'snapshot_warmup_ok':'INSTRUMENTATION_RESULT: ok=true' in capture.stdout}))

def ad_args(args):
    binary=executable('agent-device')
    if not binary: raise RuntimeError('agent-device is missing. Run bootstrap.py.')
    result=[binary,*args]
    if args and args[0] not in ('help','mcp','connect','disconnect') and not args[0].startswith('-'):
        if '--platform' not in args: result+=['--platform','android']
        if '--serial' not in args:
            if config().get('backend','local')=='limrun':
                if args[0] in ('close','artifacts'):
                    state=ROOT/'limrun-adb.json'
                    serial=json.loads(state.read_text(encoding='utf-8')).get('serial') if state.exists() else None
                else:serial=limrun_adb.ensure(sys.modules[__name__])
            else:serial=SERIAL
            if serial:result+=['--serial',serial]
    if config().get('backend','local')=='limrun' and args and args[0] not in ('help','mcp') and not args[0].startswith('-') and '--session' not in args:
        result+=['--session',REMOTE_SESSION]
    return result

def inspect_apk(path):
    path=Path(path).resolve()
    with zipfile.ZipFile(path) as z:
        abis=sorted({n.split('/')[1] for n in z.namelist() if n.startswith('lib/') and n.endswith('.so') and len(n.split('/'))>=3})
        if 'AndroidManifest.xml' not in z.namelist(): raise RuntimeError('Not a standalone APK. For XAPK/APKS install the correct base + splits together; do not treat the container as an APK.')
    info={'path':str(path),'native_abis':abis,'size_bytes':path.stat().st_size}
    aapt=SDK/'build-tools/35.0.0/aapt'
    if aapt.exists():
        r=run([aapt,'dump','badging',path],timeout=45,check=False)
        if not r.returncode:
            for key,pattern in [('package',r"^package: name='([^']+)'"),('min_sdk',r"^sdkVersion:'([^']+)'"),('target_sdk',r"^targetSdkVersion:'([^']+)'"),('launchable_activity',r"^launchable-activity: name='([^']+)'")]:
                match=re.search(pattern,r.stdout,re.MULTILINE)
                if match: info[key]=match.group(1)
            info['has_launchable_activity']='launchable_activity' in info
    analyzer=executable('apkanalyzer')
    if analyzer:
        for key,subcommand in [('package','application-id'),('min_sdk','min-sdk'),('target_sdk','target-sdk')]:
            if key in info: continue
            r=run([analyzer,'manifest',subcommand,path],timeout=45,check=False)
            if not r.returncode: info[key]=r.stdout.strip()
            else: info.setdefault('inspection_errors',[]).append({'field':key,'error':(r.stderr or r.stdout)[-1000:]})
    else:
        info['inspection_errors']=[{'error':'apkanalyzer is unavailable; restore SDK command-line and build tools.'}]
    return info

def timeout_output(exc):
    chunks=[]
    for value in (exc.stdout,exc.stderr):
        if value: chunks.append(value.decode(errors='replace') if isinstance(value,bytes) else value)
    return ''.join(chunks)+'\n'+str(exc)+'\n'

def smoke(apk, package, out, expect):
    details=inspect_apk(apk)
    if details.get('has_launchable_activity') is False:
        raise RuntimeError('APK has no launchable activity; it cannot be tested with a foreground app smoke flow.')
    package=package or details.get('package')
    if not package: raise RuntimeError('Package ID could not be read; supply --package with the verified manifest ID.')
    target=prepare()
    out=Path(out).resolve(); out.mkdir(parents=True,exist_ok=True)
    result={'status':'running','apk':details,'package':package,'target':target,'checks':[],'scope':'launch, UI snapshot, screenshot, optional text assertion; not full functional coverage'}
    local=target['backend']=='local'
    current_operation=None
    try:
        if local or target['backend']=='limrun':
            supported=adb('shell','getprop','ro.product.cpu.abilist').stdout.strip().split(',')
            result['device_abis']=supported
            api=adb('shell','getprop','ro.build.version.sdk').stdout.strip()
            result['device_api']=api
            if details.get('min_sdk','').isdigit() and int(details['min_sdk'])>int(api): raise RuntimeError('APK minSdk exceeds this emulator API. Provision a compatible image.')
            if details['native_abis'] and not set(supported).intersection(details['native_abis']): raise RuntimeError('APK native ABI does not match the device. Provision a matching device; do not remove native libraries.')
            adb('logcat','-c')
        open_args=['open',package,'--relaunch','--timeout','180000','--json']
        if details.get('launchable_activity'):
            open_args+=['--activity',package+'/'+details['launchable_activity']]
        if local and not os.access('/dev/kvm',os.R_OK|os.W_OK):
            open_args+=['--no-test-ime']
        commands=[('install',['install',package,str(Path(apk).resolve())]),('open',open_args)]
        if expect: commands.append(('assert-text',['wait','text',expect,'30000','--json']))
        commands += [('snapshot',['snapshot','-i','--timeout','180000','--json']),('screenshot',['screenshot',str(out/'screen.png'),'--json'])]
        for name,args in commands:
            current_operation=name
            if name=='install' and local:
                r=adb('install','-r','--no-streaming',str(Path(apk).resolve()),timeout=240,check=False)
            else:
                r=run(ad_args(args),timeout=180,check=False)
            (out/f'{name}.txt').write_text(r.stdout+r.stderr, encoding='utf-8')
            result['checks'].append({'name':name,'passed':r.returncode==0})
            if r.returncode: raise RuntimeError(f'{name} failed; see {out}/{name}.txt')
            if name=='snapshot':
                capture=json.loads(r.stdout).get('data',{})
                app_surface=not capture.get('androidSnapshot',{}).get('systemSurfaceOnly',False)
                result['checks'].append({'name':'app-surface-visible','passed':app_surface})
                if not app_surface:
                    raise RuntimeError('A system overlay covers the app. Preserve the snapshot and resolve the blocker before claiming an app UI pass.')
        current_operation=None
        if local or (ROOT/'limrun-adb.json').exists():
            pid=adb('shell','pidof',package,check=False).stdout.strip()
            result['checks'].append({'name':'process-running','passed':bool(pid)})
            if not pid: raise RuntimeError('The app process is no longer running; inspect logcat.')
        result['status']='launch_and_capture_passed'
    except (RuntimeError,subprocess.TimeoutExpired) as exc:
        result['status']='failed'; result['error']=str(exc)
        if isinstance(exc,subprocess.TimeoutExpired) and current_operation:
            (out/f'{current_operation}.txt').write_text(timeout_output(exc))
            result['checks'].append({'name':current_operation,'passed':False,'reason':'timeout'})
    finally:
        if local or (ROOT/'limrun-adb.json').exists():
            try:
                r=adb('logcat','-d','-t','1500','-v','threadtime',timeout=90,check=False)
                (out/'logcat.txt').write_text(r.stdout+r.stderr, encoding='utf-8')
                if r.returncode: result.setdefault('diagnostic_errors',[]).append({'operation':'logcat','returncode':r.returncode})
            except (RuntimeError,subprocess.TimeoutExpired) as exc:
                (out/'logcat.txt').write_text(timeout_output(exc) if isinstance(exc,subprocess.TimeoutExpired) else str(exc))
                result.setdefault('diagnostic_errors',[]).append({'operation':'logcat','error':str(exc)})
        try:
            r=run(ad_args(['close']),timeout=90,check=False)
            (out/'close.txt').write_text(r.stdout+r.stderr, encoding='utf-8')
            if r.returncode: result.setdefault('diagnostic_errors',[]).append({'operation':'close','returncode':r.returncode})
        except (RuntimeError,subprocess.TimeoutExpired) as exc:
            (out/'close.txt').write_text(timeout_output(exc) if isinstance(exc,subprocess.TimeoutExpired) else str(exc))
            result.setdefault('diagnostic_errors',[]).append({'operation':'close','error':str(exc)})
        if not local:
            try:result['cloud_cleanup']=limrun_adb.stop(sys.modules[__name__])
            except (RuntimeError,subprocess.TimeoutExpired) as exc:
                result.setdefault('diagnostic_errors',[]).append({'operation':'delete-owned-cloud-instance','error':str(exc)})
        (out/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    sub.add_parser('doctor')
    p=sub.add_parser('prepare');p.add_argument('--timeout',type=int,default=420)
    p=sub.add_parser('inspect');p.add_argument('apk')
    p=sub.add_parser('ad');p.add_argument('args',nargs=argparse.REMAINDER)
    p=sub.add_parser('bridge');p.add_argument('args',nargs=argparse.REMAINDER)
    p=sub.add_parser('docker');p.add_argument('args',nargs=argparse.REMAINDER)
    p=sub.add_parser('artemis');p.add_argument('args',nargs=argparse.REMAINDER)
    p=sub.add_parser('smoke');p.add_argument('apk');p.add_argument('--package');p.add_argument('--out',required=True);p.add_argument('--expect-text')
    sub.add_parser('stop')
    args=parser.parse_args()
    try:
        if args.command=='artemis':
            # Find the independently saved specialist by metadata, including after reconciliation.
            skills=Path.home()/'.codex/skills/remote-skills'
            candidates=[]
            for folder in skills.iterdir():
                manifest=folder/'SKILL.md'
                if manifest.is_file() and re.search(r'^name:\s*artemis-android\s*$',manifest.read_text(encoding='utf-8'),re.M):
                    helper=folder/'scripts/artemis_work.py'
                    if helper.is_file(): candidates.append(helper)
            if len(candidates)!=1:
                raise RuntimeError('Install the independent artemis-android skill; expected one specialist adapter.')
            forwarded=args.args[1:] if args.args[:1]==['--'] else args.args
            os.execv(sys.executable,[sys.executable,str(candidates[0]),*forwarded])
        if config().get('backend')=='docker' and args.command not in ('inspect','docker','artemis'):
            helper=Path(__file__).resolve().parent/'docker_android.py'
            forwarded=sys.argv[1:]
            forwarded[0]={'prepare':'start','bridge':'ad'}.get(forwarded[0],forwarded[0])
            if forwarded[0]=='ad':
                if forwarded[1:2]==['--']: forwarded.pop(1)
                if forwarded[1:3]==['--backend','docker']: del forwarded[1:3]
                forwarded.insert(1,'--')
            if forwarded[0]=='smoke' and '--package' in forwarded:
                # The Docker smoke verifies the package directly from the APK.
                i=forwarded.index('--package');del forwarded[i:i+2]
            os.execv(sys.executable,[sys.executable,str(helper),*forwarded])
        if args.command=='docker':
            helper=Path(__file__).resolve().parent/'docker_android.py'
            forwarded=args.args[1:] if args.args[:1]==['--'] else args.args
            os.execv(sys.executable,[sys.executable,str(helper),*forwarded])
        if args.command=='doctor': result=doctor()
        elif args.command=='prepare': result=prepare(args.timeout)
        elif args.command=='inspect': result=inspect_apk(args.apk)
        elif args.command=='smoke': result=smoke(args.apk,args.package,args.out,args.expect_text)
        elif args.command=='stop':
            if config().get('backend','local')=='local':
                identity=adb('emu','avd','name',check=False).stdout.splitlines()
                if not identity or identity[0]!=AVD: raise RuntimeError('The managed AVD is not present; refusing to stop another device.')
                r=adb('emu','kill',check=False);result={'stopped':r.returncode==0,'serial':SERIAL}
                (ROOT/'ready-cache.json').unlink(missing_ok=True)
                (ROOT/'helpers-ready.json').unlink(missing_ok=True)
            else:
                state=ROOT/'limrun-adb.json'
                if state.exists():run([executable('agent-device'),'close','--session',REMOTE_SESSION],check=False)
                result=limrun_adb.stop(sys.modules[__name__])
                (ROOT/'remote-connected').unlink(missing_ok=True)
                (ROOT/'remote-connected.json').unlink(missing_ok=True)
        else:
            forwarded=args.args[1:] if args.args[:1]==['--'] else args.args
            if not forwarded: raise RuntimeError('ad requires an agent-device command.')
            if forwarded[:2]==['--backend','docker']:
                helper=Path(__file__).resolve().parent/'docker_android.py'
                os.execv(sys.executable,[sys.executable,str(helper),'ad','--',*forwarded[2:]])
            if config().get('backend','local')=='limrun' and forwarded[0] in ('connect','disconnect'):
                result=prepare() if forwarded[0]=='connect' else limrun_adb.stop(sys.modules[__name__])
                print(json.dumps(result,ensure_ascii=False,indent=2));return 0
            if args.command=='bridge':
                def value(flag):
                    return forwarded[forwarded.index(flag)+1] if flag in forwarded and forwarded.index(flag)+1<len(forwarded) else None
                external=value('--platform') not in (None,'android') or (value('--serial') not in (None,SERIAL)) or any(f in forwarded for f in ('--udid','--device'))
                if external:
                    binary=executable('agent-device')
                    if not binary: raise RuntimeError('agent-device is missing.')
                    os.execvpe(binary,[binary,*forwarded],environment())
            if forwarded[0]=='disconnect':
                (ROOT/'remote-connected').unlink(missing_ok=True)
                (ROOT/'remote-connected.json').unlink(missing_ok=True)
            if forwarded[0] not in ('help','connect','disconnect') and not forwarded[0].startswith('-'):
                prepare()
            delegated=ad_args(forwarded)
            os.execvpe(delegated[0],delegated,environment())
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return 1 if result.get('status')=='failed' else 0
    except (RuntimeError,subprocess.TimeoutExpired,OSError,ValueError,zipfile.BadZipFile) as exc:
        print(json.dumps({'status':'blocked','error':str(exc),'app_test_performed':False},ensure_ascii=False),file=sys.stderr)
        return 2

if __name__=='__main__': sys.exit(main())
