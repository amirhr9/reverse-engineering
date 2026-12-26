#!/usr/bin/env python3
"""Bounded specialist; device lifecycle belongs to Android Test."""
import argparse,json,os,shutil,signal,subprocess,sys,time
from pathlib import Path
HOME=Path(os.environ.get('ARTEMIS_WORK_HOME',str(Path.home()/'.local/share/artemis-work')))
PIN='351ca8422f7b5b54e80a9c1ce03a222e02415b6b'
KEYS=('GEMINI_API_KEY','GOOGLE_API_KEY','OPENAI_API_KEY','ANTHROPIC_API_KEY','OPEN_ROUTER_API_KEY','XAI_API_KEY')
def environment():
    e=os.environ.copy()
    e.update(ARTEMIS_APP_DIR=str(HOME/'state'),ARTEMIS_KEEP_DEVICE_AWAKE='false',ARTEMIS_DESKTOP_NOTIFY='false',LANGCHAIN_TRACING_V2='false',LANGSMITH_TRACING='false')
    for k in ('OPENCLAW_WEBHOOK_URL','MCP_NOTIFICATION_WEBHOOK','ARTEMIS_WEBHOOK_URL','ARTEMIS_NOTIFY_CMD'):e.pop(k,None)
    return e
def doctor():
    root=HOME/'runtime'; python=root/('.venv/Scripts/python.exe' if os.name=='nt' else '.venv/bin/python')
    adb=os.environ.get('ADB') or shutil.which('adb')
    candidate=Path.home()/'.local/share/android-test/sdk/platform-tools/adb'
    if not adb and candidate.is_file():adb=str(candidate)
    keys=False; head=None
    if python.is_file():
        code='from artemis.config import settings; from artemis.config.settings import is_placeholder_key; import json; print(json.dumps({"credential_present":any(not is_placeholder_key(getattr(settings,k,None)) for k in '+repr(KEYS)+')}))'
        try:
            r=subprocess.run([str(python),'-c',code],cwd=root,env=environment(),capture_output=True,text=True,timeout=30)
            for line in reversed(r.stdout.splitlines()):
                if line.startswith('{'):keys=bool(json.loads(line)['credential_present']);break
        except (OSError,ValueError,subprocess.TimeoutExpired):pass
    if (root/'.git').is_dir():head=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()
    return {'runtime_installed':python.is_file(),'commit':head,'pinned_revision':head==PIN,'adb':adb,'model_credential_present':keys,'device_allocated':False,'actual_apk_test_performed':False}
def _k32():
    import ctypes
    from ctypes import wintypes
    k32 = ctypes.WinDLL('kernel32', use_last_error=True)
    k32.CreateJobObjectW.argtypes = [wintypes.LPVOID, wintypes.LPCWSTR]
    k32.CreateJobObjectW.restype = wintypes.HANDLE
    k32.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD]
    k32.SetInformationJobObject.restype = wintypes.BOOL
    k32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    k32.AssignProcessToJobObject.restype = wintypes.BOOL
    k32.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
    k32.TerminateJobObject.restype = wintypes.BOOL
    k32.CloseHandle.argtypes = [wintypes.HANDLE]
    k32.CloseHandle.restype = wintypes.BOOL
    return k32


def _win_job(proc):
    import ctypes
    from ctypes import wintypes

    class JOBOBJECT_BASIC_LIMIT_INFORMATION(ctypes.Structure):
        _fields_ = [
            ('PerProcessUserTimeLimit', ctypes.c_int64),
            ('PerJobUserTimeLimit', ctypes.c_int64),
            ('LimitFlags', wintypes.DWORD),
            ('MinimumWorkingSetSize', ctypes.c_size_t),
            ('MaximumWorkingSetSize', ctypes.c_size_t),
            ('ActiveProcessLimit', wintypes.DWORD),
            ('Affinity', ctypes.c_size_t),
            ('PriorityClass', wintypes.DWORD),
            ('SchedulingClass', wintypes.DWORD),
        ]

    class IO_COUNTERS(ctypes.Structure):
        _fields_ = [(n, ctypes.c_uint64) for n in ('ReadOperationCount', 'WriteOperationCount', 'OtherOperationCount', 'ReadTransferCount', 'WriteTransferCount', 'OtherTransferCount')]

    class JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
        _fields_ = [
            ('BasicLimitInformation', JOBOBJECT_BASIC_LIMIT_INFORMATION),
            ('IoInfo', IO_COUNTERS),
            ('ProcessMemoryLimit', ctypes.c_size_t),
            ('JobMemoryLimit', ctypes.c_size_t),
            ('PeakProcessMemoryUsed', ctypes.c_size_t),
            ('PeakJobMemoryUsed', ctypes.c_size_t),
        ]

    k32 = _k32()
    job = k32.CreateJobObjectW(None, None)
    if not job:
        return None
    info = JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
    info.BasicLimitInformation.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    if not k32.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info)):
        k32.CloseHandle(job)
        return None
    if not k32.AssignProcessToJobObject(job, wintypes.HANDLE(int(proc._handle))):
        k32.CloseHandle(job)
        return None
    return job


def _win_reap_job(job, k32=None):
    if not job:
        return
    k32 = k32 or _k32()
    k32.TerminateJobObject(job, 1)
    k32.CloseHandle(job)


def bounded(cmd,env,cwd,output,seconds):
    start=time.monotonic();expired=False
    with output.open('w', encoding='utf-8') as log:
        p=subprocess.Popen(cmd,env=env,cwd=cwd,stdout=log,stderr=subprocess.STDOUT,start_new_session=(os.name=='posix'))
        job = _win_job(p) if os.name == 'nt' else None
        try:
            try:rc=p.wait(timeout=seconds)
            except subprocess.TimeoutExpired:
                expired=True
                if os.name == 'posix':
                    os.killpg(p.pid,signal.SIGTERM)
                    try:rc=p.wait(timeout=5)
                    except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);rc=p.wait()
                else:
                    _win_reap_job(job); job = None
                    rc=p.wait(timeout=5)
        finally:
            # Reap the owned group/job on success, failure, timeout and interruption.
            if os.name == 'posix':
                try:
                    os.killpg(p.pid,signal.SIGTERM)
                    time.sleep(.2)
                    os.killpg(p.pid,signal.SIGKILL)
                except ProcessLookupError:
                    pass
            elif job:
                _win_reap_job(job)
                job = None
            try:p.wait(timeout=1)
            except subprocess.TimeoutExpired:p.kill();p.wait()
    return {'status':'timeout' if expired else ('execution_completed' if rc==0 else 'execution_failed'),'exit_code':rc,'elapsed_seconds':round(time.monotonic()-start,2),'apk_assertions_passed':False}
def execute(a):
    d=doctor(); blockers=[];config=Path(a.config).resolve()
    if not d['runtime_installed'] or not d['pinned_revision']:blockers.append('runtime_not_pinned_or_installed')
    if not d['model_credential_present']:blockers.append('model_auth_required')
    if not config.is_file():blockers.append('model_config_missing')
    if not d['adb']:blockers.append('adb_missing')
    else:
        try:
            r=subprocess.run([d['adb'],'-s',a.serial,'get-state'],capture_output=True,text=True,timeout=10)
            if r.returncode or r.stdout.strip()!='device':blockers.append('explicit_device_not_ready')
        except (OSError,subprocess.TimeoutExpired):blockers.append('adb_check_failed')
    out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True,mode=0o700)
    if blockers:result={'status':'blocked','blockers':blockers,'actual_apk_test_performed':False,'device_allocated':False}
    else:
        e=environment();e.update(ADB_DEVICE_SERIAL=a.serial,ARTEMIS_ARTEMIS_JSONC=str(config))
        e['PATH']=str(Path(d['adb']).parent)+os.pathsep+e.get('PATH','')
        artemis_bin = HOME / ('runtime/.venv/Scripts/artemis.exe' if os.name == 'nt' else 'runtime/.venv/bin/artemis')
        cmd=[str(artemis_bin),'run',a.goal,'--profile',a.profile,'--device-serial',a.serial,'--standalone','--traces-path',str(out/'traces')]
        if a.profile=='pro':cmd+=['--verification-level','strict']
        result=bounded(cmd,e,HOME/'runtime',out/'execution.log',a.seconds)
        result.update(device_allocated=False,profile=a.profile,serial=a.serial,commit=PIN,requires_independent_assertions=True)
    (out/'adapter-result.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
    return 0 if result['status']=='execution_completed' else 2
def main():
    def terminated(signum,frame):raise SystemExit(128+signum)
    signal.signal(signal.SIGTERM,terminated)
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='command',required=True);s.add_parser('doctor')
    r=s.add_parser('run');r.add_argument('--serial',required=True);r.add_argument('--goal',required=True);r.add_argument('--config',required=True);r.add_argument('--out',required=True)
    r.add_argument('--profile',choices=['flash','pro'],default='pro')
    r.add_argument('--seconds',type=int,choices=range(15,301),metavar='15..300',default=180)
    a=p.parse_args()
    if a.command=='doctor':print(json.dumps(doctor(),indent=2));return 0
    return execute(a)
if __name__=='__main__':sys.exit(main())
