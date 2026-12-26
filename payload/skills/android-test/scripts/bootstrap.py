#!/usr/bin/env python3
"""Restore the pinned Linux SDK and agent-device integration for android-test."""
import argparse
import hashlib
import json
import os
import platform
import shlex
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

SKILL=Path(__file__).resolve().parent.parent
ROOT=Path(os.environ.get('ANDROID_TEST_HOME',str(Path.home()/'.local/share/android-test'))).resolve()
SDK=ROOT/'sdk'
AVDS=ROOT/'avd'
NAME='Work_Android_30'

def unpack(archive,destination):
    destination=destination.resolve();destination.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        for member in z.infolist():
            target=(destination/member.filename).resolve()
            if not target.is_relative_to(destination): raise RuntimeError('Unsafe archive member')
            if (member.external_attr>>16)&0o170000==0o120000: raise RuntimeError('Symlink ZIP entries are not supported')
        z.extractall(destination)
        for member in z.infolist():
            mode=member.external_attr>>16
            if mode&0o111: (destination/member.filename).chmod(mode&0o777)

def run(args,**kwargs):
    subprocess.run([str(a) for a in args],check=True,**kwargs)

def configure(allow_software,backend):
    AVDS.mkdir(parents=True,exist_ok=True)
    device=AVDS/f'{NAME}.avd';device.mkdir(exist_ok=True)
    (AVDS/f'{NAME}.ini').write_text(f'avd.ini.encoding=UTF-8\npath={device}\ntarget=android-30\n')
    settings={'AvdId':NAME,'avd.ini.displayname':'Work Android 11 API 30','avd.ini.encoding':'UTF-8','abi.type':'x86_64','hw.cpu.arch':'x86_64','hw.cpu.ncore':'4','hw.ramSize':'2048','hw.lcd.width':'480','hw.lcd.height':'800','hw.lcd.density':'160','hw.keyboard':'yes','hw.mainKeys':'no','hw.gpu.enabled':'yes','hw.gpu.mode':'swiftshader','hw.audioInput':'no','hw.audioOutput':'no','hw.camera.back':'none','hw.camera.front':'none','disk.dataPartition.size':'2G','image.sysdir.1':'system-images/android-30/google_apis/x86_64/','tag.id':'google_apis','tag.display':'Google APIs','runtime.network.latency':'none','runtime.network.speed':'full','showDeviceFrame':'no','fastboot.forceColdBoot':'yes','fastboot.forceFastBoot':'no','PlayStore.enabled':'false'}
    # Do not wipe user data when restoring configuration.
    (device/'config.ini').write_text(''.join(f'{k}={v}\n' for k,v in settings.items()))
    (ROOT/'config.json').write_text(json.dumps({'backend':backend,'allow_software':allow_software,'avd':NAME,'port':5560},indent=2))

def wrappers():
    bindir=Path.home()/'.local/bin';bindir.mkdir(parents=True,exist_ok=True)
    shutil.copy2(SKILL/'scripts/android_test.py',ROOT/'android_test.py')
    shutil.copy2(SKILL/'scripts/limrun_adb.py',ROOT/'limrun_adb.py')
    shutil.copy2(SKILL/'scripts/docker_android.py',ROOT/'docker_android.py')
    docker_root=Path(os.getenv('DOCKER_ANDROID_HOME',str(Path.home()/'.local/share/docker-android'))).resolve()
    docker_root.mkdir(parents=True,exist_ok=True)
    shutil.copy2(SKILL/'references/docker-android-pins.json',docker_root/'manifest.json')
    prefix=f'#!/bin/sh\nexec {shlex.quote(sys.executable)} {shlex.quote(str(ROOT/"android_test.py"))}'
    for name,suffix in [('android-test',' "$@"\n'),('agent-device-android',' ad -- "$@"\n'),('agent-device-work',' bridge -- "$@"\n')]:
        path=bindir/name;path.write_text(prefix+suffix, encoding='utf-8');path.chmod(0o755)
    path=bindir/'docker-android-test'
    path.write_text(f'#!/bin/sh\nexec {shlex.quote(sys.executable)} {shlex.quote(str(ROOT/"docker_android.py"))} "$@"\n');path.chmod(0o755)
    (ROOT/'mcp-config.json').write_text(json.dumps({'mcpServers':{'android-test':{'command':str(bindir/'agent-device-android'),'args':['mcp']}}},indent=2))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--downloads-dir',type=Path)
    p.add_argument('--kit',type=Path,help='Saved agent-device-work-kit-0.21.20.zip for offline recovery')
    p.add_argument('--native-deb',type=Path,help='libxkbfile1 .deb from the host distribution')
    p.add_argument('--allow-software',action='store_true')
    p.add_argument('--backend',choices=['local','limrun'],default='local')
    args=p.parse_args()
    if platform.system()!='Linux' or platform.machine()!='x86_64': raise RuntimeError('This pinned SDK bundle targets Linux x86_64. Use a compatible remote Android target on other hosts.')
    ROOT.mkdir(parents=True,exist_ok=True)
    cache=(args.downloads_dir or ROOT/'downloads').resolve();cache.mkdir(parents=True,exist_ok=True)
    binpath=str(Path.home()/'.local/bin')+os.pathsep+os.getenv('PATH','')
    if not shutil.which('agent-device',path=binpath) or not (Path.home()/'.local/share/agent-device-work/android/platform-tools/adb').exists():
        if not args.kit: raise RuntimeError('Restore the saved agent-device kit from Library and pass its local ZIP with --kit. Do not install an unspecified latest version.')
        kitroot=ROOT/'agent-kit'
        unpack(args.kit,kitroot)
        run(['bash',kitroot/'agent-device-work-kit/install-linux.sh'])
    agent=shutil.which('agent-device',path=binpath)
    version=subprocess.run([agent,'--version'],capture_output=True,text=True,check=True).stdout.strip()
    if version!='0.21.20': raise RuntimeError(f'This integration was verified with agent-device 0.21.20, found {version}; verify the new contracts before changing the pin.')
    source_adb=Path.home()/'.local/share/agent-device-work/android/platform-tools'
    SDK.mkdir(parents=True,exist_ok=True)
    if not (SDK/'platform-tools/adb').exists(): shutil.copytree(source_adb,SDK/'platform-tools',dirs_exist_ok=True)
    if args.backend=='local':
        manifest=json.loads((SKILL/'references/sdk-packages.json').read_text(encoding='utf-8'))
        for pkg in manifest['packages']:
            archive=cache/pkg['name']
            if not archive.exists() and pkg.get('parts') and all((cache/p['name']).exists() for p in pkg['parts']):
                temporary=archive.with_suffix('.partial')
                with temporary.open('wb') as target:
                    for part in pkg['parts']:
                        fragment=cache/part['name']
                        with fragment.open('rb') as handle: digest=hashlib.file_digest(handle,'sha256').hexdigest()
                        if digest!=part['sha256']: raise RuntimeError(f'Recovery part checksum failed: {part["name"]}')
                        with fragment.open('rb') as handle: shutil.copyfileobj(handle,target)
                temporary.replace(archive)
            def valid():
                if not archive.exists() or archive.stat().st_size!=pkg['size']: return False
                with archive.open('rb') as handle: official_ok=hashlib.file_digest(handle,'sha1').hexdigest()==pkg['sha1']
                with archive.open('rb') as handle: pinned_ok=hashlib.file_digest(handle,'sha256').hexdigest()==pkg['sha256']
                return official_ok and pinned_ok
            if not valid():
                temporary=archive.with_suffix('.partial')
                run(['curl','-fL','--retry','2','--max-time','1800',pkg['url'],'-o',temporary])
                temporary.replace(archive)
            if not valid(): raise RuntimeError(f'Official checksum failed: {pkg["name"]}')
            dest=SDK/pkg['destination']
            installed=SDK/pkg['installed_check']
            if not installed.exists():
                unpack(archive,dest)
                if pkg.get('rename'):
                    old,new=[SDK/x for x in pkg['rename']];old.rename(new)
        if args.native_deb:
            run(['dpkg-deb','--extract',args.native_deb,ROOT/'native'])
        elif not Path('/usr/lib/x86_64-linux-gnu/libxkbfile.so.1').exists() and not (ROOT/'native/usr/lib/x86_64-linux-gnu/libxkbfile.so.1').exists():
            host=dict(line.split('=',1) for line in Path('/etc/os-release').read_text(encoding='utf-8').splitlines() if '=' in line)
            pkg=manifest['native_dependency']
            if host.get('ID','').strip('"')!=pkg['distribution'] or host.get('VERSION_ID','').strip('"')!=pkg['version']:
                raise RuntimeError('Install the host distribution libxkbfile library or supply --native-deb for private extraction.')
            archive=cache/pkg['name']
            if not archive.exists(): run(['curl','-fL','--retry','2','--max-time','120',pkg['url'],'-o',archive])
            with archive.open('rb') as handle: digest=hashlib.file_digest(handle,'sha256').hexdigest()
            if digest!=pkg['sha256']: raise RuntimeError('Native dependency checksum mismatch')
            run(['dpkg-deb','--extract',archive,ROOT/'native'])
        configure(args.allow_software,args.backend)
    else:
        lim=shutil.which('lim',path=binpath)
        if not lim or not subprocess.run([lim,'version'],capture_output=True,text=True,check=True).stdout.startswith('lim/0.35.1 '):
            run([shutil.which('npm') or 'npm','install','--global','--prefix',Path.home()/'.local','lim@0.35.1','--ignore-scripts','--no-audit','--no-fund'])
        configure(False,args.backend)
    wrappers()
    run([sys.executable,ROOT/'android_test.py','doctor'])
    print('Installed commands: ~/.local/bin/android-test and ~/.local/bin/agent-device-android')
    print('MCP configuration generated; it is not automatically registered as a ChatGPT plugin.')

if __name__=='__main__':
    try: main()
    except (RuntimeError,OSError,ValueError,subprocess.CalledProcessError,zipfile.BadZipFile) as exc:
        print(f'Bootstrap blocked: {exc}',file=sys.stderr);sys.exit(2)
