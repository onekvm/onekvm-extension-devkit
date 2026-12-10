#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Signing with onekvm-ext and the checks deploy runs on the device.

The device scripts run here with the local sh and gpg, a temporary directory
in place of /data/onekvm-devkit and a stand-in for onekvm-extension.
"""
import importlib.machinery
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import fcntl
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools/onekvm-ext"
# Devices run the scripts with BusyBox sh.
SHELL = ["busybox", "sh"] if shutil.which("busybox") else ["sh"]


def load_tool():
    loader = importlib.machinery.SourceFileLoader("onekvm_ext_signing", str(TOOL))
    spec = importlib.util.spec_from_loader("onekvm_ext_signing", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


@unittest.skipIf(shutil.which("gpg") is None or shutil.which("flock") is None, "needs GnuPG and flock")
class SigningTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="onekvm-ext-sign-")
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.tool = load_tool()
        self.device = self.directory / "device"
        self.marker = self.directory / "allow-unsigned"
        self.lock = str(self.directory / "devkit.lock")
        self.calls = self.directory / "calls"
        bin_dir = self.directory / "bin"
        bin_dir.mkdir()
        fake = bin_dir / "onekvm-extension"
        fake.write_text('#!/bin/sh\necho "$*" >>"$CALLS"\n'
                        'if [ "$1" = install-local ]; then [ -e "$MARKER" ] && cat >"$CALLS.package"; fi\n')
        fake.chmod(0o755)
        self.env = {**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}",
                    "CALLS": str(self.calls), "MARKER": str(self.marker)}
        self.use_home("developer")

    def use_home(self, name):
        home = self.directory / name
        os.environ["ONEKVM_EXT_HOME"] = str(home)
        self.addCleanup(os.environ.pop, "ONEKVM_EXT_HOME", None)
        self.addCleanup(subprocess.run, ["gpgconf", "--homedir", str(home / "gnupg"), "--kill", "all"],
                        capture_output=True, check=False)

    def device_run(self, script, data):
        return subprocess.run([*SHELL, "-c", script], input=data, env=self.env, capture_output=True, check=False)

    def trust(self):
        fingerprint = self.tool.signing_key()
        result = self.device_run(self.tool.keys_script("import", str(self.device), self.lock),
                                 self.tool.gpg("--armor", "--export", fingerprint))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(fingerprint, result.stdout.decode())
        # gpg's notes about the missing agent stay hidden.
        self.assertEqual(result.stderr, b"")
        return fingerprint

    def stream(self, path):
        stream = path.open("rb")
        self.addCleanup(stream.close)
        return stream

    def deploy(self, package, signature):
        script = self.tool.deploy_script("notes", True, signature.read_text(), str(self.device), str(self.marker), self.lock)
        return self.device_run(script, package.read_bytes())

    def package(self, content=b"package"):
        package = self.directory / "onekvm-extension-notes_0.1.0-r0_all.ipk"
        package.write_bytes(content)
        return package, self.tool.sign_file(package)

    def test_device_installs_a_package_signed_by_a_trusted_key(self):
        fingerprint = self.trust()
        package, signature = self.package()
        result = self.deploy(package, signature)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"Signed by {fingerprint}", result.stdout.decode())
        self.assertEqual(self.calls.read_text().splitlines(),
                         ["install-local --enable-after-install=true", "status notes"])
        self.assertEqual(Path(f"{self.calls}.package").read_bytes(), b"package")
        self.assertFalse(self.marker.exists())
        self.assertEqual([path.name for path in self.device.iterdir()], ["trusted.kbx"])

    def test_device_refuses_changed_packages_and_other_keys(self):
        self.trust()
        package, signature = self.package()
        package.write_bytes(b"changed")
        self.assertEqual(self.deploy(package, signature).returncode, self.tool.CHANGED_PACKAGE)
        self.use_home("someone-else")
        package, signature = self.package()
        self.assertEqual(self.deploy(package, signature).returncode, self.tool.UNTRUSTED_SIGNATURE)
        self.assertFalse(self.calls.exists())
        self.assertFalse(self.marker.exists())

    def test_device_without_keys_and_removed_keys(self):
        package, signature = self.package()
        self.assertEqual(self.deploy(package, signature).returncode, self.tool.NO_TRUSTED_KEY)
        fingerprint = self.trust()
        result = self.device_run(self.tool.keys_script(fingerprint, str(self.device), self.lock), b"")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        self.assertIn("trusts no onekvm-ext signing key", result.stdout.decode())
        self.assertFalse(self.device.exists())
        self.assertEqual(self.deploy(package, signature).returncode, self.tool.NO_TRUSTED_KEY)
        self.assertFalse(self.calls.exists())

    def test_device_reports_unknown_fingerprints_and_empty_keyrings(self):
        self.trust()
        result = self.device_run(self.tool.keys_script("0" * 40, str(self.device), self.lock), b"")
        self.assertEqual(result.returncode, 3)
        self.assertIn("is not registered", result.stderr.decode())
        (self.device / "trusted.kbx").write_bytes(b"")
        result = self.device_run(self.tool.keys_script("import", str(self.device), self.lock), b"not a key")
        self.assertEqual(result.returncode, 2)
        self.assertIn(b"gpg:", result.stderr)  # shown when gpg fails
        result = self.device_run(self.tool.keys_script("list", str(self.device), self.lock), b"")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("trusts no onekvm-ext signing key", result.stdout.decode())

    @unittest.skipIf(shutil.which("busybox") is None, "needs BusyBox sh")
    def test_signal_during_install_removes_the_marker_and_the_package(self):
        self.trust()
        package, signature = self.package()
        fake = Path(self.env["PATH"].split(":")[0]) / "onekvm-extension"
        fake.write_text('#!/bin/sh\ntouch "$CALLS.started"; sleep 2\n')
        script = self.tool.deploy_script("notes", True, signature.read_text(), str(self.device), str(self.marker), self.lock)
        process = subprocess.Popen(["busybox", "sh", "-c", script], stdin=subprocess.PIPE, env=self.env,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        process.stdin.write(package.read_bytes())
        process.stdin.close()
        started = Path(f"{self.calls}.started")
        for _ in range(600):
            if started.exists():
                break
            time.sleep(0.05)
        self.assertTrue(self.marker.exists())
        process.terminate()
        process.wait(timeout=60)
        self.assertFalse(self.marker.exists())
        self.assertEqual([path.name for path in self.device.iterdir()], ["trusted.kbx"])

    def test_device_runs_one_command_at_a_time(self):
        self.trust()
        package, signature = self.package()
        # The stand-in installer records whether the marker allowed its upload.
        fake = Path(self.env["PATH"].split(":")[0]) / "onekvm-extension"
        fake.write_text('#!/bin/sh\n[ "$1" = install-local ] || exit 0\n'
                        'if [ -e "$MARKER" ]; then echo allowed; else echo refused; fi >>"$CALLS"\nsleep 1\n')
        script = self.tool.deploy_script("notes", True, signature.read_text(), str(self.device), str(self.marker),
                                         self.lock)
        with open(self.lock, "a") as held:
            fcntl.flock(held, fcntl.LOCK_EX)
            first = subprocess.Popen([*SHELL, "-c", script], stdin=self.stream(package), env=self.env,
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            time.sleep(0.5)
            self.assertIsNone(first.poll())
            self.assertFalse(self.calls.exists())
        second = subprocess.Popen([*SHELL, "-c", script], stdin=self.stream(package), env=self.env,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        outputs = [process.communicate(timeout=120) for process in (first, second)]
        self.assertEqual([process.returncode for process in (first, second)], [0, 0], outputs)
        self.assertIn(b"Waiting for another onekvm-ext", outputs[0][1])
        self.assertEqual(self.calls.read_text().splitlines(), ["allowed", "allowed"])
        self.assertFalse(self.marker.exists())
        result = self.device_run(self.tool.keys_script("all", str(self.device), self.lock), b"")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.device.exists())
        result = self.device_run(self.tool.keys_script("0" * 40, str(self.device), self.lock), b"")
        self.assertEqual(result.returncode, 3)
        self.assertIn("is not registered", result.stderr.decode())

    def test_device_with_an_empty_keyring_trusts_no_key(self):
        fingerprint = self.trust()
        home = self.directory / "device-gnupg"
        home.mkdir(mode=0o700)
        subprocess.run(["gpg", "--homedir", home, "--batch", "--yes", "--no-autostart", "--no-default-keyring",
                        "--keyring", self.device / "trusted.kbx", "--delete-keys", fingerprint],
                       capture_output=True, check=True)
        package, signature = self.package()
        self.assertEqual(self.deploy(package, signature).returncode, self.tool.NO_TRUSTED_KEY)
        self.assertFalse(self.calls.exists())

    def test_pack_signs_its_package(self):
        target = self.directory / "onekvm-extension-notes"
        result = subprocess.run([TOOL, "new", target, "--no-git"], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        result = subprocess.run([TOOL, "pack", target], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Created signing key", result.stderr)
        package = Path(result.stdout.strip())
        signature = package.with_name(package.name + ".asc")
        self.assertTrue(signature.read_text().startswith("-----BEGIN PGP SIGNATURE-----"))
        self.trust()
        self.assertEqual(self.deploy(package, signature).returncode, 0)


if __name__ == "__main__":
    unittest.main()
