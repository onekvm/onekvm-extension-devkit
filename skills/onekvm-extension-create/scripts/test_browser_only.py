"""Keep browser-only exemptions from applying to device-side extensions."""
import copy
import unittest

from validate_manifest import Validator, onekvm_extension_browser_only


class BrowserOnlyTests(unittest.TestCase):
    def setUp(self):
        self.manifest = {
            "manifest_version": 1, "id": "static-tool", "version": "0.1.0",
            "api_version": 2, "architecture": "all", "kind": "service",
            "entrypoint": "bin/noop", "permissions": [], "capabilities": [],
            "i18n": {locale: {"name": "Static tool", "description": "Browser tool"}
                     for locale in ("default", "zh", "zh-TW")},
            "toolbox": {"items": [{"id": "tool", "title": "Tool",
                "presentation": "window", "view": {
                    "renderer": "vue", "entrypoint": "web/tool.js"}}]},
            "settings_schema": {"type": "object", "additionalProperties": False,
                "required": ["service_enabled"], "properties": {
                    "service_enabled": {"type": "boolean", "title": "Service",
                        "i18n": {"default": "Service", "zh": "服务", "zh-TW": "服務"},
                        "default": False, "readOnly": True}}},
            "secret_fields": [],
        }

    def test_static_tool_can_omit_limits_and_healthcheck(self):
        self.assertTrue(onekvm_extension_browser_only(self.manifest))
        self.assertEqual(Validator(self.manifest).validate(), [])

    def test_service_must_be_locked_off(self):
        for key, value in (("default", True), ("readOnly", False), ("default", 0)):
            with self.subTest(key=key, value=value):
                manifest = copy.deepcopy(self.manifest)
                manifest["settings_schema"]["properties"]["service_enabled"][key] = value
                self.assertFalse(onekvm_extension_browser_only(manifest))
                self.assertTrue(any("resource_limits" in error
                                    for error in Validator(manifest).validate()))

    def test_device_side_declarations_require_limits(self):
        for field in ("permissions", "capabilities", "kernel_modules", "controller",
                      "methods", "services", "lifecycle", "routes", "socket_activation",
                      "settings_reload", "auth_provider", "video", "directories"):
            with self.subTest(field=field):
                manifest = copy.deepcopy(self.manifest)
                manifest[field] = ["backend"]
                self.assertFalse(onekvm_extension_browser_only(manifest))
        manifest = copy.deepcopy(self.manifest)
        manifest["permissions"] = ["network"]
        errors = Validator(manifest).validate()
        self.assertTrue(any("resource_limits" in error for error in errors))
        self.assertTrue(any("healthcheck" in error for error in errors))

    def test_healthcheck_still_needs_process_limits(self):
        self.manifest["healthcheck"] = {
            "type": "exec", "command": ["bin/noop"], "timeout_seconds": 5}
        errors = Validator(self.manifest).validate()
        self.assertTrue(any("resource_limits" in error for error in errors))

    def test_invalid_explicit_limits_are_not_ignored(self):
        self.manifest["resource_limits"] = {}
        self.assertTrue(any("resource_limits" in error
                            for error in Validator(self.manifest).validate()))


if __name__ == "__main__":
    unittest.main()
