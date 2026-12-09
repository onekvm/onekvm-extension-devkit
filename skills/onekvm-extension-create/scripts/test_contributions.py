import tempfile
import unittest
from pathlib import Path

from validate_manifest import Validator


class ContributionsTests(unittest.TestCase):
    def errors(self, document, root=None):
        validator = Validator(document, root)
        validator.contributions(document)
        return validator.errors

    def test_provider_name_is_independent_and_contribution_identity_is_scoped(self):
        document = {"id": "example", "extension_points": [{"id": "example.widget", "version": 1}],
                    "contributions": [{"point": "other.widget", "id": "w", "version": 1}]}
        self.assertEqual(self.errors(document), [])
        document["extension_points"][0]["id"] = "other.widget"
        document["extension_points"][0]["aliases"] = ["example.widget"]
        self.assertEqual(self.errors(document), [])
        document["extension_points"].append({"id":"example.widget", "version":1})
        self.assertTrue(self.errors(document))

    def test_duplicate_ids_versions_and_undeclared_methods_are_rejected(self):
        item = {"point": "screen-display.widget", "id": "widget", "version": 1}
        self.assertTrue(self.errors({"contributions": [item, item]}))
        self.assertTrue(self.errors({"contributions": [{**item, "version": True}]}))
        self.assertTrue(self.errors({"contributions": [{**item, "version": 2**32}]}))
        self.assertTrue(self.errors({"contributions": [{**item, "id": "bad_id"}]}))
        self.assertTrue(self.errors({"contributions": [{**item, "extra": False}]}))
        self.assertTrue(self.errors({"contributions": [{**item, "method": False}]}))
        self.assertTrue(self.errors({"contributions": [{**item, "method": "missing"}]}))
        self.assertEqual(self.errors({"methods": [{"name": "status"}], "contributions": [{**item, "method": "status"}]}), [])

    def test_staged_screen_bundles_require_both_files_and_stay_in_payload(self):
        item = {"point": "screen-display.home", "id": "home", "version": 1, "data": {"bundle": "screen-home"}}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "package"
            bundle = root / "screen-home"
            bundle.mkdir(parents=True)
            self.assertTrue(self.errors({"contributions": [item]}, root))
            (bundle / "main.vue-vapor.js").write_text("source")
            (bundle / "main.vue-vapor.pak").write_bytes(b"resources")
            self.assertEqual(self.errors({"contributions": [item]}, root), [])
            (Path(directory) / "outside").write_text("outside")
            (bundle / "main.vue-vapor.js").unlink()
            (bundle / "main.vue-vapor.js").symlink_to(Path(directory) / "outside")
            self.assertTrue(self.errors({"contributions": [item]}, root))

    def test_traversal_and_oversized_contribution_data_are_rejected(self):
        item = {"point": "screen-display.widget", "id": "widget", "version": 1}
        self.assertTrue(self.errors({"contributions": [{**item, "data": {"bundle": "../outside"}}]}))
        self.assertTrue(self.errors({"contributions": [{**item, "data": {"value": "中" * 6000}}]}))

    def test_screen_app_metadata(self):
        data = {"title": "Counter", "i18n": {"zh-TW": "計數器", "zh_tw": {"title": "計數器"}},
                "icon": "settings.png", "bundle": "screen-app", "controls": ["touch", "rotary"],
                "runtime": "pocketjs-vue-vapor", "bridge_version": 2,
                "required_features": ["rpc", "state-events"], "order": 40,
                "permissions": {"rpc": [{"methods": ["status"], "configure": True}]}}
        item = {"point": "screen-display.app", "id": "main", "version": 1, "data": data}
        doc = {"id": "example", "methods": {"status": {}}, "contributions": [item]}
        self.assertEqual(self.errors(doc), [])
        for field, value in (("title", 6), ("i18n", {"zh": 6}), ("icon", "letter"),
                             ("bundle", "../app"), ("controls", ["keyboard"]),
                             ("runtime", "node"), ("bridge_version", 3),
                             ("required_features", ["unknown"]), ("order", 2**31),
                             ("permissions", {"rpc": [{"methods": ["missing"]}]}),
                             ("permissions", {"rpc": [{"extension": "other", "methods": ["status"]}]})):
            with self.subTest(field=field, value=value):
                self.assertTrue(self.errors({**doc, "contributions": [{**item, "data": {**data, field: value}}]}))

    def test_screen_app_checks_packaged_ico1_icon(self):
        data = {"bundle": "screen-app", "icon": "icon.bin"}
        doc = {"contributions": [{"point": "screen-display.app", "id": "main", "version": 1, "data": data}]}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bundle = root / "screen-app"
            bundle.mkdir()
            (bundle / "main.vue-vapor.js").touch()
            (bundle / "main.vue-vapor.pak").touch()
            (bundle / "icon.bin").write_bytes(b"ICO1\x01\x00\x01\x00\xff\xff\xff")
            self.assertEqual(self.errors(doc, root), [])
            (bundle / "icon.bin").write_bytes(b"incomplete")
            self.assertTrue(any("ICO1" in error for error in self.errors(doc, root)))


if __name__ == "__main__":
    unittest.main()
