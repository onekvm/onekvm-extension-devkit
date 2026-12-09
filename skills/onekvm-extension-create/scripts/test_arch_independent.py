import copy
import unittest

from test_command_methods import MANIFEST
from validate_manifest import Validator


class ArchIndependentTests(unittest.TestCase):
    def setUp(self):
        self.doc = copy.deepcopy(MANIFEST)
        self.doc.pop("architecture", None)

    def errors(self):
        return Validator(self.doc, arch_independent=True).validate()

    def test_manifest_without_architecture_is_valid(self):
        self.assertEqual(self.errors(), [])
        self.doc["architecture"] = ""
        self.assertEqual(self.errors(), [])

    def test_architecture_is_still_required_by_default(self):
        self.assertTrue(any("architecture" in error for error in Validator(self.doc).validate()))

    def test_architecture_and_runtime_images_are_rejected(self):
        self.doc["architecture"] = "aarch64"
        self.assertIn("an architecture-independent package must not set architecture", self.errors())
        del self.doc["architecture"]
        self.doc["runtime_image"] = {"path": "runtime/x.raw", "sha256": "0" * 64}
        self.assertIn("runtime_image requires an architecture", self.errors())


if __name__ == "__main__":
    unittest.main()
