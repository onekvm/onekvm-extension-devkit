import io
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from test_signing import load_tool


def package(path, name, dependencies="", script=None, extra=""):
    fields = f"Package: {name}\nVersion: 1\nArchitecture: all\nDepends: {dependencies}\n{extra}"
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

    def test_accepts_mqtt_and_rejects_unbundled_shlib(self):
        package(self.ipk, "onekvm-extension-mqtt", "onekvm-extension-dedicated-account,\n libssl3")
        self.tool.validate_package(self.ipk, "mqtt")
        package(self.ipk, "onekvm-extension-mqtt", "libmosquitto1 (>= 2.1.4)")
        with self.assertRaisesRegex(ValueError, "libmosquitto1.*bundle the library"):
            self.tool.validate_package(self.ipk, "mqtt")
        package(self.ipk, "onekvm-extension-mqtt", "curl")
        with self.assertRaisesRegex(ValueError, "unsupported dependency .curl."):
            self.tool.validate_package(self.ipk, "mqtt")

    def test_checks_component_dependencies_against_the_frontend_name(self):
        for name, dependency in sorted(self.tool.COMPONENT_DEPENDENCIES):
            with self.subTest(name=name, dependency=dependency):
                package(self.ipk, name, dependency)
                self.tool.validate_package(self.ipk, name.removeprefix("onekvm-extension-"))
                package(self.ipk, "onekvm-extension-other", dependency)
                with self.assertRaisesRegex(ValueError, "unsupported dependency"):
                    self.tool.validate_package(self.ipk, "other")

    def test_rejects_all_extension_maintainer_scripts(self):
        for script in ("preinst", "postinst", "prerm", "postrm"):
            with self.subTest(script=script):
                package(self.ipk, "onekvm-extension-samba", script=f"./{script}")
                with self.assertRaisesRegex(ValueError, f"script {script} is forbidden"):
                    self.tool.validate_package(self.ipk, "samba")

    def test_developer_packages_cannot_supply_or_request_a_privileged_runtime(self):
        for name, deps, extra in (
            ("onekvm-extension-samba", "onekvm-samba-runtime", ""),
            ("onekvm-samba-runtime", "", ""),
            ("onekvm-extension-samba", "", "X-OneKVM-Privileged-Runtime: samba\n"),
        ):
            with self.subTest(name=name, deps=deps, extra=extra):
                package(self.ipk, name, deps, extra=extra)
                with self.assertRaisesRegex(ValueError, "OneKVM release-signed package feed"):
                    self.tool.validate_package(self.ipk, "samba")


    def test_recognizes_only_registered_samba_runtime_recipe(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            recipe = root / "oe-recipes/recipes-onekvm/samba/onekvm-samba-runtime_0.1.0.bb"
            metadata = (
                'ONEKVM_COMPONENT_GIT_URI ??= "git://github.com/onekvm/onekvm-extension-samba.git;protocol=https;branch=main"\n'
                'PACKAGE_ADD_METADATA_IPK:${PN} = "X-OneKVM-Privileged-Runtime: samba"\n'
            )
            manifest = {"id": "samba", "runtime_identity": "dedicated",
                        "privileged_runtime": "onekvm-samba-runtime"}
            with patch.object(self.tool, "git", return_value=""):
                self.assertTrue(self.tool.registered_samba_runtime(root, recipe, metadata, manifest))
                for candidate, content, frontend in [
                    (recipe, metadata, dict(manifest, id="third-party")),
                    (recipe, metadata.replace("onekvm/onekvm-extension-samba", "third-party/samba"), manifest),
                    (recipe, metadata.replace(": samba", ": other"), manifest),
                    (recipe.with_name("onekvm-extension-third-party_0.1.0.bb"), metadata, manifest),
                ]:
                    self.assertFalse(self.tool.registered_samba_runtime(root, candidate, content, frontend))
            with patch.object(self.tool, "git", return_value=None):
                self.assertFalse(self.tool.registered_samba_runtime(root, recipe, metadata, manifest))
