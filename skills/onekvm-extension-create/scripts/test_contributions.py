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
                    "contributions": [{"point": "screen-display.home", "id": "home", "version": 1}]}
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


if __name__ == "__main__":
    unittest.main()
