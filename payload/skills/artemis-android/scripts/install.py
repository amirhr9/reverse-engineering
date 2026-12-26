#!/usr/bin/env python3
"""Install isolated pinned Artemis, without global agent configuration."""
import argparse, json, os, shutil, subprocess
from pathlib import Path
PIN='351ca8422f7b5b54e80a9c1ce03a222e02415b6b'
URL='https://github.com/google/artemis.git'
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source')
    p.add_argument('--skip-web',action='store_true')
    p.add_argument('--dev',action='store_true')
    a=p.parse_args()
    home=Path(os.environ.get('ARTEMIS_WORK_HOME',str(Path.home()/'.local/share/artemis-work')))
    root=home/'runtime'; home.mkdir(parents=True,exist_ok=True,mode=0o700)
    uv=shutil.which('uv')
    if not uv: raise SystemExit('uv is required')
    if not root.exists():
        subprocess.run(['git','clone','--no-checkout',a.source or URL,str(root)],check=True)
        subprocess.run(['git','-C',str(root),'checkout','--detach',PIN],check=True)
    head=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()
    if head!=PIN: raise SystemExit('Revision mismatch; preserve existing runtime')
    if subprocess.check_output(['git','-C',str(root),'diff','--name-only','HEAD'],text=True).strip():
        raise SystemExit('Tracked runtime was changed; preserve it before restoration')
    subprocess.run([uv,'sync','--frozen']+(['--extra','dev'] if a.dev else []),cwd=root,check=True)
    # Support the host's SOCKS proxy without changing upstream lock.
    subprocess.run([uv,'pip','install','--python',str(root/('.venv/Scripts/python.exe' if os.name=='nt' else '.venv/bin/python')),'socksio==1.0.0'],check=True)
    if not a.skip_web:
        subprocess.run([shutil.which('npm') or 'npm','ci','--prefix','apps/showcase_ui','--no-audit','--no-fund'],cwd=root,check=True)
        subprocess.run([shutil.which('npm') or 'npm','run','build','--prefix','apps/showcase_ui'],cwd=root,check=True)
    record={'source':URL,'commit':PIN,'runtime':str(root),'web_built':(root/'apps/showcase_ui/dist/frontend/browser/index.html').is_file(),'socksio':'1.0.0'}
    (home/'installation.json').write_text(json.dumps(record,indent=2)+'\n')
    bindir=Path.home()/'.local/bin'; bindir.mkdir(parents=True,exist_ok=True)
    adapter=Path(__file__).resolve().with_name('artemis_work.py')
    wrapper=bindir/'artemis-work'
    wrapper.write_text('#!/usr/bin/env python3\nimport os,sys\nos.execv(sys.executable,[sys.executable,'+repr(str(adapter))+',*sys.argv[1:]])\n')
    wrapper.chmod(0o755)
    print(json.dumps(record))
if __name__=='__main__': main()
