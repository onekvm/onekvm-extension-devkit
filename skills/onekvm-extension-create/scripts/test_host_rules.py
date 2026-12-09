import copy
import tempfile
import unittest
from pathlib import Path

from test_command_methods import MANIFEST
from validate_manifest import Validator


class HostRulesTests(unittest.TestCase):
    def setUp(self):
        self.doc = copy.deepcopy(MANIFEST)

    def assert_valid(self, root=None):
        self.assertEqual(Validator(self.doc, root).validate(), [])

    def assert_error(self, substring, root=None):
        errors = Validator(self.doc, root).validate()
        self.assertTrue(any(substring in error for error in errors), errors)

    def test_legacy_manifest_version_and_architecture(self):
        del self.doc["manifest_version"]
        self.assert_valid()
        self.doc["manifest_version"] = 0
        self.doc["architecture"] = "riscv64"
        self.assert_valid()
        self.doc["manifest_version"] = True
        self.doc["architecture"] = "unknown"
        self.assert_error("manifest_version")
        self.assert_error("architecture")

    def test_legacy_api_manifest(self):
        self.doc = {"id": "example-counter", "api_version": 1, "version": "1", "architecture": "arm",
                    "permissions": [], "entrypoint": "bin/counter"}
        self.assert_valid()
        self.doc.update(manifest_version=2, permissions=["storage-transaction-write"])
        self.assert_error("storage write permission")

    def test_capabilities_and_container_permission(self):
        self.doc.update(permissions=["container-admin"], capabilities=["video.webrtc", "video.edid.read",
                        "video.edid.write", "video.configure", "camera.h264", "system.status"])
        self.assert_valid()
        self.doc["capabilities"].append("video.unknown")
        self.assert_error("capabilities")
        self.doc.update(kind="protocol", permissions=["network", "container-admin"])
        self.assert_error("administer the host")

    def test_route_auth_and_unix_filename(self):
        self.doc["routes"] = [
            {"path": "api", "backend": "unix", "socket": "server.sock", "auth": "passthrough"},
            {"path": "assets", "backend": "file", "auth": "session"},
            {"path": "callback", "backend": "file", "auth": "public"},
        ]
        self.assert_valid()
        self.doc["routes"][0]["socket"] = "bad\0socket"
        self.doc["routes"][2]["auth"] = "anonymous"
        self.assert_error("socket filename")
        self.assert_error("auth is unsupported")

    def test_controller_stop_timeout_and_writes_userdata(self):
        self.doc.update(entrypoint="bin/counter", stop_timeout_seconds=25,
                        controller={"runtime": "executable", "entrypoint": "bin/counter", "timeout_seconds": 5},
                        methods={"add": {"command": [], "writes_userdata": True}})
        self.assert_valid()
        self.doc["stop_timeout_seconds"] = 26
        self.doc["methods"]["add"]["command"] = ["bin/counter"]
        self.assert_error("stop_timeout_seconds")
        self.assert_error("cannot declare command with controller")
        self.doc["stop_timeout_seconds"] = 5
        del self.doc["controller"]
        self.assert_error("stop_timeout_seconds")

    def test_legacy_object_command_needs_no_entrypoint(self):
        self.doc["methods"] = {"status": {"command": ["bin/counter"]}}
        self.assert_valid()
        self.doc["methods"]["status"]["command"] = []
        self.assert_error("entrypoint is required")

    def test_auth_command_timeout_and_references(self):
        self.doc["auth_provider"] = {"method": "status", "cancel_method": "add",
                                     "login": "web/login.js", "enroll": "web/enroll.js"}
        self.doc["methods"][0]["timeout_seconds"] = 120
        self.doc["methods"][1]["timeout_seconds"] = 30
        self.assert_valid()
        self.doc["methods"][0]["timeout_seconds"] = 121
        self.doc["methods"][1]["timeout_seconds"] = 31
        self.doc["auth_provider"]["enroll"] = "web/../enroll.js"
        self.assert_error("1 to 120")
        self.assert_error("1 to 30")
        self.assert_error("auth_provider.enroll")
        self.doc["auth_provider"]["cancel_method"] = "missing"
        self.assert_error("auth_provider.cancel_method")

    def test_shell_and_vue_payload(self):
        self.doc["shell"] = {"entrypoint": "web/shell.js"}
        self.doc["page"] = {"title": "Counter", "entrypoint": "web/page.js", "renderer": "vue"}
        self.assert_valid()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "bin").mkdir()
            (root / "bin/counter").touch(mode=0o755)
            (root / "web").mkdir()
            page = root / "web/page.js"
            page.write_text('runtime.register("different-id", {})', encoding="utf-8")
            self.assert_error("page registers", root)
            self.assert_error("shell.entrypoint", root)
            (root / "web/shell.js").touch()
            page.write_text('runtime.register("example-counter", {})', encoding="utf-8")
            self.assert_valid(root)

    def test_socket_activation_uses_declared_settings(self):
        properties = self.doc["settings_schema"]["properties"]
        properties.update(address={"title": "Address", "type": "string"},
                          port={"title": "Port", "type": "integer"})
        self.doc.update(entrypoint="bin/counter", permissions=["network"],
                        socket_activation={"address_setting": "address", "port_setting": "port"})
        self.assert_valid()
        self.doc["settings_reload"] = "watch"
        properties["port"]["type"] = "string"
        self.assert_error("restart-based settings")
        self.assert_error("declared integer setting")

    def test_services_namespace_and_count(self):
        self.doc["services"] = [
            {"id": "worker", "i18n": self.doc["i18n"], "unit": "onekvm-example-counter-worker.service"},
            {"id": "other", "i18n": self.doc["i18n"], "unit": "onekvm-extension-example-counter.service"},
        ]
        self.assert_valid()
        self.doc["services"][0]["unit"] = "onekvm-example-counterfeit.service"
        self.assert_error("extension namespace")
        self.doc["services"] *= 9
        self.assert_error("at most 16")

    def test_directory_and_setting_constraints(self):
        self.doc["directories"] = [{"id": "a", "kind": "edid", "path": "presets", "location": "data", "writable": True}]
        self.doc["settings_schema"]["properties"]["label"] = {"title": "Label", "type": "string", "maxLength": 3, "default": "中"}
        self.assert_valid()
        self.doc["directories"][0]["location"] = "package"
        self.doc["settings_schema"]["properties"]["label"]["default"] = "中文"
        self.assert_error("only data directories")
        self.assert_error("default has the wrong type or range")

    def test_runtime_image_rejects_unmanaged_process(self):
        self.doc["runtime_image"] = {"path": "runtime/example-counter.raw", "sha256": "a" * 64}
        self.assert_valid()
        self.doc["permissions"] = ["container-admin"]
        self.assert_error("host-managed sandboxed")
