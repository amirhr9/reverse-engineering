#!/usr/bin/env python3
"""Bounded Limrun Android ownership through the official CLI's ADB tunnel."""
import json,os,re,signal,subprocess,time
if os.name=='posix':
    import fcntl
from pathlib import Path

def _write(path,data):
    path.write_text(json.dumps(data));path.chmod(0o600)

def preflight(at):
    if not at.limrun_key():
        raise RuntimeError('Limrun organization authentication is required for this pinned CLI bridge. Run official lim login securely.')
    # Pinned agent-device 0.21.20 ignores direct instance variables; never silently allocate through it.
    if any(os.getenv(n) for n in ('LIM_ANDROID_INSTANCE_URL','LIM_ANDROID_INSTANCE_TOKEN','LIM_ANDROID_INSTANCE_ADB_URL')):
        raise RuntimeError('This managed ADB bridge owns its bounded instance. Remove externally supplied instance variables; do not pass them to agent-device 0.21.20.')
    at.run([at.executable('lim'),'android','list','--json','--quiet'],timeout=45)
    return {'backend':'limrun','status':'connection_verified','transport':'official-lim-adb','instance_allocated_by_prepare':False,'app_test_performed':False}

def ensure(at):
    with (at.ROOT/'limrun-adb.lock').open('a',encoding='utf-8') as lock:
        if os.name=='posix':
            fcntl.flock(lock,fcntl.LOCK_EX)
        elif os.name=='nt':
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(),msvcrt.LK_LOCK,1)
        return _ensure(at)

def _ensure(at):
    state_path=at.ROOT/'limrun-adb.json'
    state=json.loads(state_path.read_text(encoding='utf-8')) if state_path.exists() else {}
    ns=os.stat('/proc/self/ns/net').st_ino if os.name=='posix' and Path('/proc/self/ns/net').exists() else 'windows'
    if state.get('network_namespace')==ns and time.time()-state.get('created_at',0)<state.get('hard_seconds',0)-15:
        try:
            os.kill(state['tunnel_pid'],0)
            p=at.run([at.executable('adb'),'-s',state['serial'],'get-state'],timeout=5,check=False)
            if p.returncode==0 and p.stdout.strip()=='device':return state['serial']
        except (KeyError,OSError,subprocess.TimeoutExpired):pass
    if state:stop(at)
    preflight(at)
    hard=int(at.config().get('limrun_hard_seconds',300))
    if not 60<=hard<=1800:raise RuntimeError('Managed Limrun hard timeout must be between 60 and 1800 seconds.')
    p=at.run([at.executable('lim'),'android','create','--hard-timeout',f'{hard}s','--inactivity-timeout','2m','--os-version','15','--display-name','android-test','--label','purpose=android-test','--no-connect','--no-open','--json','--quiet'],timeout=180)
    data=json.loads(p.stdout);iid=data['metadata']['id']
    state={'instance_id':iid,'owned':True,'created_at':time.time(),'hard_seconds':hard,'network_namespace':ns}
    _write(state_path,state)
    try:
        log=at.ROOT/'limrun-adb-tunnel.log'
        with log.open('w') as f:
            process=subprocess.Popen([at.executable('lim'),'android','connect','--id',iid,'--no-create','--no-daemon'],env=at.environment(),stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,start_new_session=(os.name=='posix'))
        log.chmod(0o600);state['tunnel_pid']=process.pid;_write(state_path,state)
        deadline=time.monotonic()+45
        while time.monotonic()<deadline:
            match=re.search(r'Tunnel started on (127\.0\.0\.1:\d+)',log.read_text(encoding='utf-8'))
            if match:break
            if process.poll() is not None:raise RuntimeError('Official Limrun ADB tunnel exited; inspect its private log.')
            time.sleep(.2)
        else:raise RuntimeError('Official Limrun ADB tunnel did not become ready within 45 seconds.')
        serial=match.group(1)
        at.run([at.executable('adb'),'connect',serial],timeout=15)
        at.run([at.executable('adb'),'-s',serial,'get-state'],timeout=15)
        state['serial']=serial;_write(state_path,state)
        return serial
    except Exception:
        stop(at);raise

def stop(at):
    path=at.ROOT/'limrun-adb.json'
    if not path.exists():return {'backend':'limrun','stopped':True,'instance_deleted':False}
    state=json.loads(path.read_text(encoding='utf-8'))
    # Delete only the instance recorded as created by this bridge. Never choose "last instance".
    if state.get('owned') and state.get('instance_id'):
        at.run([at.executable('lim'),'android','delete',state['instance_id'],'--json','--quiet'],timeout=45)
    if state.get('network_namespace')==(os.stat('/proc/self/ns/net').st_ino if os.name=='posix' and Path('/proc/self/ns/net').exists() else 'windows') and state.get('tunnel_pid'):
        try:os.kill(state['tunnel_pid'],signal.SIGTERM)
        except ProcessLookupError:pass
    path.unlink()
    return {'backend':'limrun','stopped':True,'instance_deleted':bool(state.get('owned'))}
