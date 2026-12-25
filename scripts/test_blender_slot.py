"""Check shared Blender admission without starting Blender."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

import atelier
import blender_slot as slot
import hair_adapter


class BlenderSlotTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        home = str(self.root)
        env = patch.dict(os.environ, HOME=home, USERPROFILE=home)
        env.start()
        self.addCleanup(env.stop)

    def test_workspace_copy_waits_before_launch(self):
        other = self.root/'other'
        other.mkdir()
        shutil.copy(slot.__file__, other/'blender_slot.py')
        # Simulate a launcher exiting while its worker is still alive.
        code = """import blender_slot
with blender_slot.blender_slot():
    print('entered')
"""
        err = other/'waiting.txt'
        with slot.blender_slot() as inherited:
            worker = subprocess.Popen([sys.executable, '-c', 'input()'], stdin=subprocess.PIPE,
                                      **inherited)
        with worker:
            try:
                with err.open('w') as log:
                    peer = subprocess.Popen([sys.executable, '-B', '-c', code], cwd=other,
                                            stdout=subprocess.PIPE, stderr=log, text=True,
                                            env=dict(os.environ, TMPDIR=str(other), TEMP=str(other)))
                with peer:
                    try:
                        for _ in range(100):
                            if err.stat().st_size or peer.poll() is not None:
                                break
                            time.sleep(.05)
                        self.assertIn('waiting for local Blender slot', err.read_text())
                        self.assertIsNone(peer.poll())
                    finally:
                        worker.communicate(b'\n', timeout=5)
                    try:
                        out, _ = peer.communicate(timeout=10)
                    except subprocess.TimeoutExpired:
                        peer.kill()
                        raise
                    self.assertEqual((peer.returncode, out.strip()), (0, 'entered'))
            finally:
                if worker.poll() is None:
                    worker.kill()

    def test_launcher_failure_releases_slot_and_lock_errors_stop_launch(self):
        with self.assertRaises(OSError):
            slot.run_blender(str(self.root/'missing-executable'), [])
        with patch.object(slot, '_try_lock', side_effect=PermissionError), \
             patch.object(subprocess, 'run') as spawn:
            with self.assertRaises(PermissionError):
                slot.run_blender('blender', [])
            spawn.assert_not_called()
        with patch.object(slot.time, 'sleep', side_effect=AssertionError('slot still busy')):
            with slot.blender_slot():
                pass

    def test_worker_cannot_wait_on_itself(self):
        with patch.dict(os.environ, ATELIER_BLENDER_ACTIVE='1'), patch.object(slot, 'blender_slot') as lock:
            with self.assertRaisesRegex(RuntimeError, 'active Atelier worker'):
                slot.run_blender('blender', [])
            lock.assert_not_called()

    def test_character_and_hair_share_offline_policy(self):
        with patch.object(atelier, 'root', self.root, create=True), \
             patch.object(atelier, 'exe', 'blender', create=True), \
             patch.object(subprocess, 'run', return_value=subprocess.CompletedProcess([], 0)) as spawn:
            atelier.launch('check')
            hair_adapter.worker('blender', 'build', self.root/'job.json')
            self.assertEqual(spawn.call_count, 2)
            for call in spawn.call_args_list:
                cmd = call.args[0]
                self.assertEqual(cmd[:7], ['blender', '--background', '--offline-mode',
                                           '--factory-startup', '--disable-autoexec',
                                           '--python-exit-code', '1'])
                self.assertEqual(call.kwargs['timeout'], 1200)
                self.assertIn('startupinfo' if os.name == 'nt' else 'pass_fds', call.kwargs)
            self.assertIn(hair_adapter.ADDON, spawn.call_args.args[0])
