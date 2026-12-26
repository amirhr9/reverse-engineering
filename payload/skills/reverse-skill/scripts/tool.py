#!/usr/bin/env python3
"""Independent pinned upstream resource and runtime launcher."""
import argparse,hashlib,json,os,pathlib,shutil,subprocess,tarfile,tempfile,sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
META=json.loads((ROOT/'references/upstream.json').read_text(encoding='utf-8'))
NAME=META['adapter_name']; CACHE=pathlib.Path.home()/'.cache/independent-skills'/NAME

def source():
    archive=ROOT/'assets/upstream.tgz'
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=META['bundle_sha256']: raise SystemExit('Bundle integrity failure')
    dest=CACHE/'source'/(META['commit']+'-'+META['bundle_sha256'][:16])
    marker=dest/'.restored'
    dest.parent.mkdir(parents=True,exist_ok=True)
    # Work runs on Linux; serialize cold-cache restorations across consumers.
    with (dest.parent/(dest.name+'.lock')).open('a',encoding='utf-8') as lock:
        if os.name=='posix':
            import fcntl
            fcntl.flock(lock.fileno(),fcntl.LOCK_EX)
        elif os.name=='nt':
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(),msvcrt.LK_LOCK,1)
        with tarfile.open(archive) as tf:
            complete=all((dest/item.name).is_file() for item in tf.getmembers() if item.isfile())
        if not complete or not marker.exists() or marker.read_text(encoding='utf-8')!=META['bundle_sha256']:
            with tempfile.TemporaryDirectory(prefix=dest.name+'.staging-',dir=dest.parent) as tmp:
                staged=pathlib.Path(tmp)
                with tarfile.open(archive) as tf: tf.extractall(staged,filter='data')
                (staged/'.restored').write_text(META['bundle_sha256'], encoding='utf-8')
                if dest.exists(): shutil.rmtree(dest)
                os.replace(staged,dest)
    return dest

def runtime():
    if NAME in ('headroom','graphify'):
        env=CACHE/'venv'
        py=env/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
        executable=env/('Scripts' if os.name=='nt' else 'bin')/(NAME+('.exe' if os.name=='nt' else ''))
        if not executable.exists():
            uv=shutil.which('uv')
            lock=ROOT/'references/runtime-requirements.txt'
            reqs=['-r',str(lock)] if lock.exists() else [META['python_requirement'],*META.get('additional_python_requirements',[])]
            if uv:
                subprocess.run([uv,'venv',str(env)],check=True)
                subprocess.run([uv,'pip','install','--python',str(py),*reqs],check=True)
            else:
                subprocess.run([sys.executable,'-m','venv',str(env)],check=True)
                subprocess.run([str(py),'-m','pip','install',*reqs],check=True)
        return executable
    if NAME=='claude-mem':
        dest=CACHE/'npm'; exe=dest/('node_modules/.bin/claude-mem.cmd' if os.name=='nt' else 'node_modules/.bin/claude-mem')
        if not exe.exists():
            dest.mkdir(parents=True,exist_ok=True)
            for f in ('package.json','package-lock.json'):
                shutil.copyfile(ROOT/'references'/f,dest/f)
            npm_exe=shutil.which('npm') or 'npm'; subprocess.run([npm_exe,'ci','--prefix',str(dest),'--ignore-scripts','--no-audit','--no-fund'],check=True)
        return exe
    raise SystemExit('This is an instruction/script collection, not a standalone daemon')

p=argparse.ArgumentParser(); p.add_argument('action',choices=['source','list','read','doctor','run','apktool','apktool-status']); p.add_argument('args',nargs=argparse.REMAINDER); a=p.parse_args(); src=source()
if a.action=='source': print(src)
elif a.action=='list':
    print('\n'.join(str(x.relative_to(src)) for x in sorted(src.rglob('SKILL.md'))))
elif a.action=='read':
    if len(a.args)!=1: p.error('read requires one relative source path')
    target=(src/a.args[0]).resolve()
    if not target.is_relative_to(src.resolve()) or not target.is_file(): raise SystemExit('Invalid source path')
    print(target.read_text(encoding='utf-8'))
elif a.action=='doctor':
    result={'name':NAME,'commit':META['commit'],'customization':META.get('customization','none'),'project_license_gate':False,'scope_denials_enforced':True,'source_ready':(src/META['entry']).is_file(),'automatic_activation':False}
    if NAME=='reverse-skill':
        probe=subprocess.run([sys.executable,str(src/'skills/scripts/shared-apktool.py'),'--shared-status'],capture_output=True,text=True)
        result['apktool_provider']=json.loads(probe.stdout) if probe.returncode==0 else {'ready':False,'error':probe.stderr.strip(),'legacy_fallback':False}
    if NAME in ('headroom','graphify','claude-mem'): result['executable']=str(runtime()); result['executable_ready']=runtime().exists()
    print(json.dumps(result,indent=2)); raise SystemExit(0 if result['source_ready'] else 1)
elif a.action in ('apktool','apktool-status'):
    args=a.args[1:] if a.args[:1]==['--'] else a.args
    if a.action=='apktool-status': args=['--shared-status']
    raise SystemExit(subprocess.call([sys.executable,str(src/'skills/scripts/shared-apktool.py'),*args]))
elif a.action=='run':
    args=a.args[1:] if a.args[:1]==['--'] else a.args
    raise SystemExit(subprocess.call([str(runtime()),*args])) if os.name=='nt' else os.execv(str(runtime()),[str(runtime()),*args])
