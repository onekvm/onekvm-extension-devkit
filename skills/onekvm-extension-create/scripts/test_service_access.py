"""Validate the service access contract with independent plugin and setting names."""
import json
import tempfile
import unittest
from pathlib import Path

from validate_manifest import Validator


class ServiceAccessTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "payload"
        self.path = self.root / "web" / "network.json"
        self.path.parent.mkdir(parents=True)
        self.fields = {
            "service_enabled": {"type": "boolean"},
            "listen": {"type": "string", "format": "network-address"},
            "check": {"type": "boolean"},
            "phrase": {"type": "string", "format": "password", "maxLength": 64},
            "broker": {"type": "string"},
            "cloud": {"type": "boolean"},
        }
        for field in self.fields.values():
            field["i18n"] = {"default": "Setting"}
        self.entry = {"point": "web.service-access", "id": "network", "version": 1}
        self.manifest = {
            "id": "example", "contributions": [self.entry],
            "page": {"renderer": "layout", "entrypoint": "web/form.json"},
            "settings_schema": {"properties": self.fields}, "secret_fields": ["/phrase"],
        }
        self.rules = {
            "address": "listen", "authentication": "check", "password": "phrase", "minimumBytes": 8,
            "requireAuthentication": {"default": "Enable authentication."},
            "requirePassword": {"default": "Enter a password.", "zh": "请输入密码。"},
        }

    def errors(self, rules=None):
        if rules is not None:
            self.path.write_text(json.dumps(rules))
        validator = Validator(self.manifest, self.root)
        validator.layout({"version": 1, "columns": 1, "sections": [{
            "title": "Access", "i18n": {"default": "Access"}, "columns": 1,
            "settings": list(self.fields),
        }]}, self.manifest["settings_schema"])
        validator.contributions(self.manifest)
        return validator.errors

    def test_optional_fields_and_unrelated_points(self):
        self.assertEqual(self.errors(self.rules), [])
        self.assertEqual(self.errors({**self.rules, "remote": ["cloud", "broker"],
                                     "addressNotice": {"default": "🔒" * 256}}), [])
        self.path.unlink()
        self.entry["point"] = "example.preview"
        self.assertEqual(self.errors(), [])

    def test_only_one_v1_declaration_on_a_writable_layout(self):
        self.entry["version"] = 2
        self.assertTrue(self.errors(self.rules))
        self.entry["version"] = 1
        (self.path.parent / "alternate.json").write_bytes(self.path.read_bytes())
        self.manifest["contributions"].append({**self.entry, "id": "alternate"})
        self.assertTrue(self.errors())
        self.manifest["contributions"].pop()
        self.fields["service_enabled"]["readOnly"] = True
        self.assertTrue(self.errors())
        self.fields["service_enabled"]["readOnly"] = False
        self.manifest["page"]["renderer"] = "vue"
        self.assertTrue(self.errors())

    def test_missing_unreadable_or_uncontained_file(self):
        self.assertTrue(self.errors())
        self.path.write_text("{")
        self.assertTrue(self.errors())
        self.assertTrue(self.errors([]))
        self.path.unlink()
        outside = self.root.parent / "external.json"
        outside.write_text(json.dumps(self.rules))
        self.path.symlink_to(outside)
        self.assertTrue(self.errors())

    def test_references_and_translated_text(self):
        for override in (
            {"address": "broker"}, {"authentication": "service_enabled"}, {"authentication": "listen"},
            {"password": "missing"}, {"password": []}, {"remote": ["phrase"]}, {"remote": [False]},
            {"remote": ["missing"]}, {"minimumBytes": 0}, {"minimumBytes": True}, {"minimumBytes": 65},
            {"addressNotice": {"default": "🔒" * 257}}, {"requirePassword": {"default": " "}},
            {"requireAuthentication": {"zh": "开启验证。"}},
        ):
            with self.subTest(override=override):
                self.assertTrue(self.errors({**self.rules, **override}))
        self.manifest["secret_fields"] = []
        self.assertTrue(self.errors(self.rules))

    def test_policy_must_reference_visible_settings(self):
        self.manifest["settings_schema"]["properties"] = {**self.fields, "hidden": {"type": "boolean"}}
        self.assertTrue(self.errors({**self.rules, "remote": ["hidden"]}))


if __name__ == "__main__":
    unittest.main()
