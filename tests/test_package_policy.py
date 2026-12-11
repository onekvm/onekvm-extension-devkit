import io
import json
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from test_signing import load_tool


def package(path, name, dependencies="", script=None, extra="", manifest=None):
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
    payload = io.BytesIO()
    if manifest is not None:
        with tarfile.open(fileobj=payload, mode="w:gz") as archive:
            data = json.dumps(manifest).encode()
            entry = tarfile.TarInfo("./data/onekvm/apps/samba/1/manifest.json")
            entry.size = len(data)
            archive.addfile(entry, io.BytesIO(data))
    with path.open("wb") as output:
        output.write(b"!<arch>\n")
        for name, member in (("debian-binary", b"2.0\n"), ("control.tar.gz", contents.getvalue()),
                             ("data.tar.gz", payload.getvalue())):
            output.write(f"{name:<16}{0:<12}{0:<6}{0:<6}{'100644':<8}{len(member):<10}`\n".encode())
            output.write(member)
            if len(member) % 2:
                output.write(b"\n")


class PackagePolicyTests(unittest.TestCase):
    samba_manifest = {"id": "samba", "api_version": 2, "runtime_identity": "dedicated",
                     "privileged_runtime": "onekvm-samba-runtime",
                     "services": [{"unit": "onekvm-samba-manager.service"}],
                     "methods": [{"name": "status", "command": ["bin/frontend"]}]}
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

    def test_registered_samba_frontend_ipk_must_match_its_own_manifest(self):
        package(self.ipk, "onekvm-extension-samba", "onekvm-samba-runtime", manifest=self.samba_manifest)
        self.tool.validate_package(self.ipk, "samba", official_samba=True)
        with self.assertRaisesRegex(ValueError, "release-signed package feed"):
            self.tool.validate_package(self.ipk, "samba")
        package(self.ipk, "onekvm-extension-samba", manifest=self.samba_manifest)
        with self.assertRaisesRegex(ValueError, "manifest.json and Depends"):
            self.tool.validate_package(self.ipk, "samba", official_samba=True)
        for manifest in (dict(self.samba_manifest, services=[]),
                         dict(self.samba_manifest, runtime_identity="shared")):
            package(self.ipk, "onekvm-extension-samba", "onekvm-samba-runtime", manifest=manifest)
            with self.assertRaisesRegex(ValueError, "unsupported privileged runtime declaration"):
                self.tool.validate_package(self.ipk, "samba", official_samba=True)
        package(self.ipk, "onekvm-samba-runtime", manifest=self.samba_manifest)
        with self.assertRaisesRegex(ValueError, "release-signed package feed"):
            self.tool.validate_package(self.ipk, "samba", official_samba=True)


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

    def test_shallow_recipe_checks_the_local_source_ancestry(self):
        root = self.ipk.parent
        metadata = ('ONEKVM_COMPONENT_GIT_URI ??= "git://github.com/onekvm/onekvm-extension-samba.git;protocol=https;branch=main"\n'
                    'PACKAGE_ADD_METADATA_IPK:${PN} = "X-OneKVM-Privileged-Runtime: samba"\n')
        relative = Path("oe-recipes/recipes-onekvm/samba/onekvm-samba-runtime_0.1.0.bb")

        def repository(name):
            source = root / name
            (source / relative.parent).mkdir(parents=True)
            (source / relative).write_text(metadata)
            subprocess.run(["git", "init", "-q", str(source)], check=True)
            subprocess.run(["git", "-C", str(source), "add", "."], check=True)
            for message in (name, "successor"):
                subprocess.run(["git", "-C", str(source), "-c", "user.email=test@example.invalid",
                                "-c", "user.name=Test", "commit", "-qm", message, "--allow-empty"], check=True)
            shallow = root / f"{name}-shallow"
            subprocess.run(["git", "clone", "-q", "--depth", "1", source.as_uri(), str(shallow)], check=True)
            return source, shallow

        official, shallow = repository("official")
        _, copied = repository("copy")
        anchor = self.tool.git(official, "rev-parse", "HEAD^")
        with patch.object(self.tool, "SAMBA_REGISTERED_REVISION", anchor):
            self.assertTrue(self.tool.registered_samba_runtime(shallow, shallow / relative, metadata, self.samba_manifest))
            self.assertFalse(self.tool.registered_samba_runtime(copied, copied / relative, metadata, self.samba_manifest))
