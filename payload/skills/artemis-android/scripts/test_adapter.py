"""Regression checks for bounded execution and honest readiness reporting."""
import contextlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import artemis_work as a

class AdapterTests(unittest.TestCase):
    def test_exit_zero_is_not_apk_pass(self):
        with tempfile.TemporaryDirectory() as d:
            r=a.bounded([sys.executable,'-c','print("fixture")'],os.environ.copy(),d,Path(d)/'log',2)
            self.assertEqual(r['status'],'execution_completed')
            self.assertFalse(r['apk_assertions_passed'])

    def test_exit_failure_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            r=a.bounded([sys.executable,'-c','raise SystemExit(3)'],os.environ.copy(),d,Path(d)/'log',2)
            self.assertEqual(r['status'],'execution_failed')
            self.assertEqual(r['exit_code'],3)

    def test_timeout_terminates_owned_group(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'pid'
            code='import os,time;open('+repr(str(path))+',"w").write(str(os.getpid()));time.sleep(30)'
            r=a.bounded([sys.executable,'-c',code],os.environ.copy(),d,Path(d)/'log',.3)
            self.assertEqual(r['status'],'timeout')
            pid = int(path.read_text(encoding='utf-8'))
            if os.name == 'posix':
                with self.assertRaises(ProcessLookupError):os.kill(pid,0)
            else:
                import ctypes
                k32 = ctypes.WinDLL('kernel32', use_last_error=True)
                h = k32.OpenProcess(0x1000, False, pid)
                alive = False
                if h:
                    code = ctypes.c_uint32()
                    if k32.GetExitCodeProcess(h, ctypes.byref(code)) and code.value == 259:
                        alive = True
                    k32.CloseHandle(h)
                self.assertFalse(alive, f'Timed-out PID {pid} is still active')

    def test_missing_prerequisites_never_launch_agent(self):
        from argparse import Namespace
        with tempfile.TemporaryDirectory() as d:
            cfg=Path(d)/'config.json';cfg.write_text('{}', encoding='utf-8')
            args=Namespace(config=str(cfg),out=d,serial='fixture-device',goal='fixture',profile='pro',seconds=15)
            state={'runtime_installed':True,'pinned_revision':True,'model_credential_present':False,'adb':None}
            with patch.object(a,'doctor',return_value=state),patch.object(a,'bounded') as launch,contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(a.execute(args),2);launch.assert_not_called()
            result=json.loads((Path(d)/'adapter-result.json').read_text(encoding='utf-8'))
            self.assertEqual(result['status'],'blocked')
            self.assertFalse(result['actual_apk_test_performed'])
            self.assertFalse(result['device_allocated'])

    def test_background_child_cannot_outlive_adapter(self):
        import time
        with tempfile.TemporaryDirectory() as d:
            heartbeat=Path(d)/'heartbeat'
            child='import signal,time;signal.signal(signal.SIGTERM,signal.SIG_IGN)\nwhile True:\n open('+repr(str(heartbeat))+',"w").write(str(time.monotonic()))\n time.sleep(.02)'
            parent='import subprocess,sys,time;subprocess.Popen([sys.executable,"-c",'+repr(child)+']);time.sleep(.15)'
            r=a.bounded([sys.executable,'-c',parent],os.environ.copy(),d,Path(d)/'log',2)
            self.assertEqual(r['status'],'execution_completed')
            # /proc may show a different PID namespace in Work; verify behavior.
            time.sleep(.1)
            stamp=heartbeat.read_text(encoding='utf-8')
            time.sleep(.2)
            self.assertEqual(heartbeat.read_text(encoding='utf-8'),stamp,'Owned child survived cleanup')

    def test_standalone_explicit_serial_and_strict_profile(self):
        from argparse import Namespace
        with tempfile.TemporaryDirectory() as d:
            cfg=Path(d)/'config.json';cfg.write_text('{}', encoding='utf-8')
            args=Namespace(config=str(cfg),out=d,serial='fixture-device',goal='fixture',profile='pro',seconds=15)
            state={'runtime_installed':True,'pinned_revision':True,'model_credential_present':True,'adb':'/fixture/adb'}
            with patch.object(a,'doctor',return_value=state),patch.object(a.subprocess,'run',return_value=Namespace(returncode=0,stdout='device\n')),patch.object(a,'bounded',return_value={'status':'execution_completed','apk_assertions_passed':False}) as launch,contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(a.execute(args),0)
                cmd=launch.call_args.args[0]
                self.assertIn('--standalone',cmd)
                self.assertEqual(cmd[cmd.index('--device-serial')+1],'fixture-device')
                self.assertEqual(cmd[cmd.index('--verification-level')+1],'strict')

    def test_no_external_notifications_or_keepalive(self):
        with patch.dict(os.environ,{'ARTEMIS_WEBHOOK_URL':'https://example.invalid','ARTEMIS_NOTIFY_CMD':'fixture'}):
            e=a.environment()
            self.assertNotIn('ARTEMIS_WEBHOOK_URL',e)
            self.assertNotIn('ARTEMIS_NOTIFY_CMD',e)
            self.assertEqual(e['ARTEMIS_KEEP_DEVICE_AWAKE'],'false')

if __name__=='__main__':unittest.main()
