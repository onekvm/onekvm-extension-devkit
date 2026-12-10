import io
from pathlib import Path
import tarfile
import tempfile
import unittest

from test_signing import load_tool


def package(path, name, dependencies="", script=None):
    fields = f"Package: {name}\nVersion: 1\nArchitecture: all\nDepends: {dependencies}\n"
    contents = io.BytesIO()
    with tarfile.open(fileobj=contents, mode="w:gz") as control:
        entries = {"./control": fields.encode()}
        if script:
            entries[script] = b"#!/bin/sh\n"
        for name, value in entries.items():
            entry = tarfile.TarInfo(name)
            entry.size = len(value)
            control.addfile(entry, io.BytesIO(value))
    with path.open("wb") as output:
        output.write(b"!<arch>\n")
        for name, member in (("debian-binary", b"2.0\n"), ("control.tar.gz", contents.getvalue()),
                             ("data.tar.gz", b"")):
            output.write(f"{name:<16}{0:<12}{0:<6}{0:<6}{'100644':<8}{len(member):<10}`\n".encode())
            output.write(member)
            if len(member) % 2:
                output.write(b"\n")


class PackagePolicyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ipk = Path(tmp.name) / "package.ipk"
        self.tool = load_tool()

    def test_accepts_mqtt_and_rejects_unknown_dependencies(self):
        package(self.ipk, "onekvm-extension-mqtt", "ca-certificates,\n libmosquitto1 (>= 2.1.4)")
        self.tool.validate_package(self.ipk, "mqtt")
        package(self.ipk, "onekvm-extension-mqtt", "ca-certificates, curl")
        with self.assertRaisesRegex(ValueError, "unsupported dependency 'curl'"):
            self.tool.validate_package(self.ipk, "mqtt")

    def test_samba_frontend_uses_an_image_package_and_has_no_scripts(self):
        package(self.ipk, "onekvm-extension-samba", "onekvm-samba-runtime, onekvm-kernel-module-cifs")
        self.tool.validate_package(self.ipk, "samba")
        for script in ("preinst", "postinst", "prerm", "postrm"):
            package(self.ipk, "onekvm-samba-runtime", script=f"./{script}")
            with self.assertRaisesRegex(ValueError, f"script {script} is forbidden"):
                self.tool.validate_package(self.ipk, "samba")
        package(self.ipk, "onekvm-samba-runtime")
        with self.assertRaisesRegex(ValueError, "belongs to the system image"):
            self.tool.validate_package(self.ipk, "samba")
