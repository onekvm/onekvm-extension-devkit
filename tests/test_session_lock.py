#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Session locks: sessions on one computer take turns on a device.

A stand-in ssh resolves host names for `ssh -G` and records remote commands.
"""
import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools/onekvm-ext"
FAKE_SSH = """#!/bin/sh
if [ "$1" = -G ]; then
    shift
    if [ "$1" = -p ]; then port=$2; shift 2; fi
    host=${1#*@}
    [ "$host" = kvm ] && host=192.0.2.10
    printf 'user root\\nhostname %s\\nport %s\\n' "$host" "${port:-22}"
    exit 0
fi
echo "$*" >>"$SSH_CALLS"
cat >/dev/null
"""


class SessionLockTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="onekvm-ext-lock-")
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        bin_dir = self.directory / "bin"
        bin_dir.mkdir()
        (bin_dir / "ssh").write_text(FAKE_SSH)
        (bin_dir / "ssh").chmod(0o755)
        self.calls = self.directory / "ssh-calls"
        self.env = {**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}", "SSH_CALLS": str(self.calls),
                    "ONEKVM_EXT_HOME": str(self.directory / "home")}
        self.env.pop("ONEKVM_EXT_SESSION", None)
        self.env.pop("ONEKVM_EXT_LOCK_DIR", None)
        self.locks = self.directory / "home/locks"

    def run_tool(self, *arguments, session=None):
        env = dict(self.env)
        if session:
            env["ONEKVM_EXT_SESSION"] = session
        # The stand-in ssh reads stdin to its end, as ssh does: never hand it the test runner's stdin.
        return subprocess.run([TOOL, *arguments], env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                              timeout=60, check=False)

    def lock(self, *arguments):
        result = self.run_tool("lock", *arguments)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(result.stdout.startswith("export ONEKVM_EXT_SESSION="), result.stdout)
        token = result.stdout.strip().split("=", 1)[1]
        self.addCleanup(self.run_tool, "unlock", "--force", "root@192.0.2.10")
        return token

    def remote_calls(self):
        return self.calls.read_text().splitlines() if self.calls.exists() else []

    def wait_until_unlocked(self, seconds=60):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            if "is not locked" in self.run_tool("lock", "--status", "root@192.0.2.10").stdout:
                return True
            time.sleep(0.3)
        return False

    def test_only_the_session_changes_the_device(self):
        token = self.lock("root@192.0.2.10", "--owner", "agent A")
        status = self.run_tool("lock", "--status", "kvm")
        self.assertIn("locked by agent A", status.stdout)
        # Another session: stopped before ssh runs a remote command, also through an alias.
        for host in ("root@192.0.2.10", "kvm"):
            result = self.run_tool("invoke", host, "notes", "status")
            self.assertEqual(result.returncode, 75, result.stderr)
            self.assertIn("locked by agent A", result.stderr)
        self.assertEqual(self.run_tool("untrust", "kvm").returncode, 75)
        self.assertEqual(self.run_tool("lock", "kvm").returncode, 75)
        self.assertEqual(self.remote_calls(), [])
        # Reading is allowed.
        self.assertEqual(self.run_tool("status", "kvm", "notes").returncode, 0)
        # The session itself goes ahead.
        result = self.run_tool("invoke", "kvm", "notes", "status", session=token)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("onekvm-extension invoke notes status", self.remote_calls()[-1])
        # Only the session ends it.
        refused = self.run_tool("unlock", "kvm")
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("only that session can unlock it", refused.stderr)
        self.assertEqual(self.run_tool("unlock", "kvm", session=token).returncode, 0)
        self.assertEqual(self.run_tool("invoke", "kvm", "notes", "status").returncode, 0)

    def test_sessions_end_by_themselves(self):
        self.lock("root@192.0.2.10", "--for", "2s")
        self.assertTrue(self.wait_until_unlocked())
        self.assertEqual(list(self.locks.glob("*.json")), [])
        # A holder that dies releases the device too.
        token = self.lock("root@192.0.2.10")
        info = json.loads(next(self.locks.glob("*.json")).read_text())
        self.assertEqual(info["token"], token)
        pid = info["pid"]
        os.kill(pid, signal.SIGKILL)
        self.assertTrue(self.wait_until_unlocked())

    def test_locking_again_extends_the_session(self):
        token = self.lock("root@192.0.2.10", "--for", "1m")
        path = next(self.locks.glob("*.json"))
        before = json.loads(path.read_text())["expires"]
        result = self.run_tool("lock", "root@192.0.2.10", "--for", "2h", session=token)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), f"export ONEKVM_EXT_SESSION={token}")
        self.assertGreater(json.loads(path.read_text())["expires"], before + 3000)

    def test_lock_waits_for_a_running_command(self):
        self.locks.mkdir(parents=True)
        with open(self.locks / "192.0.2.10_22.lock", "a") as held:
            fcntl.flock(held, fcntl.LOCK_EX)
            busy = self.run_tool("lock", "root@192.0.2.10")
            self.assertEqual(busy.returncode, 75)
            self.assertIn("in use by another onekvm-ext command", busy.stderr)
            waiting = subprocess.Popen([TOOL, "lock", "root@192.0.2.10", "--wait", "20"], env=self.env,
                                       stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                       text=True)
            time.sleep(1.5)
            self.assertIsNone(waiting.poll())
        stdout, stderr = waiting.communicate(timeout=60)
        self.addCleanup(self.run_tool, "unlock", "--force", "root@192.0.2.10")
        self.assertEqual(waiting.returncode, 0, stderr)
        self.assertIn("Waiting", stderr)
        self.assertTrue(stdout.startswith("export ONEKVM_EXT_SESSION="))

    def test_lock_times_are_checked(self):
        for value in ("0", "25h", "soon"):
            result = self.run_tool("lock", "root@192.0.2.10", "--for", value)
            self.assertEqual(result.returncode, 2, value)


if __name__ == "__main__":
    unittest.main()
