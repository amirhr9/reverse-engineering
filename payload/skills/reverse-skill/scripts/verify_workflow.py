#!/usr/bin/env python3
"""Run local/network scope controls and strict evidence review without accessing targets."""
import argparse, importlib.util, json, os
from pathlib import Path
import re, shutil, subprocess, sys, tempfile
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--pwsh',default=shutil.which('pwsh'));args=p.parse_args()
 src=Path(subprocess.check_output([sys.executable,str(ROOT/'scripts/tool.py'),'source'],text=True).strip())
 checks=[];env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1')
 engines=[('bash',['bash'],'.sh')]
 if args.pwsh:
  pw_flags=[args.pwsh,'-NoProfile','-ExecutionPolicy','Bypass','-File'] if os.name=='nt' else [args.pwsh,'-NoProfile','-File']
  engines.append(('powershell',pw_flags,'.ps1'))
 states=[None,'pending','unknown','granted','denied','withdrawn','revoked','malformed']
 with tempfile.TemporaryDirectory(prefix='scope-policy-') as temp:
  project=Path(temp);sample=project/'input with spaces.bin';sample.write_bytes(b'local fixture\n')
  for engine,prefix,suffix in engines:
   flag=lambda bash,ps:bash if engine=='bash' else ps
   def invoke(script,argv,expected,label):
    proc=subprocess.run(prefix+[str(src/('skills/scripts/'+script+suffix))]+argv,env=env,capture_output=True,text=True)
    assert proc.returncode==expected,(label,proc.returncode,proc.stdout,proc.stderr)
    checks.append(engine+': '+label)
   for local in (True,False):
    name=engine+('-local' if local else '-network');case=project/'work'/name
    flags=[flag('--hint','-Hint'),'binary reverse',flag('--case-name','-CaseName'),name,flag('--project-root','-ProjectRoot'),str(project)]
    flags += [flag('--sample','-Sample'),str(sample)] if local else [flag('--target-url','-TargetUrl'),'https://example.test/']
    invoke('case-init',flags,0,name+' metadata initialization')
    scope=case/'scope.md';base=scope.read_text(encoding='utf-8-sig');assert '## auth' not in base
    invoke('case-init',flags+[flag('--auth-status','-AuthStatus'),'denied'],2,'explicit denied initialization rejected')
    assert scope.read_text(encoding='utf-8-sig')==base
    guard=[flag('--case-root','-CaseRoot'),str(case)]
    for state in states:
     scope.write_text(base+('' if state is None else '\n## auth\n- status: '+state+'\n'))
     blocked=state in {'denied','withdrawn','revoked','malformed'}
     expected=2 if blocked or (not local and state!='granted') else 0
     invoke('case-guard',guard,expected,name+' execution state '+str(state))
     invoke('case-guard',guard+[flag('--inputs-only','-InputsOnly')],2 if blocked else 0,name+' metadata state '+str(state))
     if blocked:
      invoke('case-guard',guard+[flag('--force','-Force')],2,name+' force cannot override '+state)
    denied=base+'\n## auth\n- status: denied\n';scope.write_text(denied, encoding='utf-8')
    invoke('case-init',flags+[flag('--auth-granted','-AuthGranted')],2,'resume cannot overwrite recorded denial')
    assert scope.read_text(encoding='utf-8-sig')==denied
    scope.write_text(base+'\n## auth\n- status: granted\n', encoding='utf-8')
    invoke('case-init',flags,0,'resume preserves established authorization')
    assert '- status: granted' in scope.read_text(encoding='utf-8-sig')
    invoke('case-guard',guard,0,'preserved authorization remains usable')
    scope.write_text(re.sub(r'(?m)^- mode:.*$', '- mode: invalid_mode',base)+'\n## auth\n- status: granted\n')
    invoke('case-guard',guard,2,'invalid network mode rejected')
    scope.write_text(re.sub(r'(?ms)^## in_scope\n.*?(?=^## |\Z)','## in_scope\n- assets:\n  []\n\n',base)+'\n## auth\n- status: granted\n')
    invoke('case-guard',guard,2,'missing input assets rejected')
  spec=importlib.util.spec_from_file_location('fixtures',src/'skills/case-review/tests/test_review_case.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  case=project/'review';module.ReviewCaseTests().write_case(case);scope=case/'scope.md'
  base=re.sub(r'(?ms)^## auth\n.*?(?=^## |\Z)','',scope.read_text(encoding='utf-8'))
  for state in states:
   scope.write_text(base+('' if state is None else '\n## auth\n- status: '+state+'\n'))
   report=module.REVIEW_CASE.review_case(case,verify_hashes=True,strict=True)
   expected='FAIL' if state in {'denied','withdrawn','revoked','malformed'} else 'PASS'
   assert report['status']==expected,(state,report)
   checks.append('strict review scope state '+str(state))
  scope.write_text(base, encoding='utf-8');(case/'evidence/sample.bin').write_bytes(b'changed')
  report=module.REVIEW_CASE.review_case(case,verify_hashes=True,strict=True)
  assert report['status']=='FAIL' and any(x['code']=='artifact.hash_mismatch' for x in report['issues'])
  checks.append('strict review rejects artifact hash tampering')
 print(json.dumps({'status':'PASS','checks_passed':len(checks),'engines':[x[0] for x in engines],'checks':checks},indent=2))
if __name__=='__main__':main()
