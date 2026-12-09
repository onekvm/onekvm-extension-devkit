"""Native views use the same resource and payload boundaries as Vue views."""
import copy
import tempfile
from pathlib import Path
import unittest

from validate_manifest import Validator, toolbox_errors
import test_browser_only as browser_fixture


class WebComponentTests(unittest.TestCase):
    def setUp(self):
        fixture = browser_fixture.BrowserOnlyTests()
        fixture.setUp()
        self.manifest = copy.deepcopy(fixture.manifest)
        self.manifest['toolbox']['items'][0]['view']['renderer'] = 'web-component'
        self.manifest['page'] = {'title': 'Native', 'renderer': 'web-component', 'entrypoint': 'web/page.js'}

    def test_page_and_toolbox_accept_native_renderer(self):
        self.assertEqual(Validator(self.manifest).validate(), [])

    def test_native_entrypoints_must_be_javascript(self):
        self.manifest['page']['entrypoint'] = 'web/source.vue'
        self.manifest['toolbox']['items'][0]['view']['entrypoint'] = '../tool.js'
        errors = Validator(self.manifest).validate()
        self.assertTrue(any('page.entrypoint' in error for error in errors))
        self.assertTrue(any('resource path' in error for error in errors))

    def test_toolbox_keeps_renderer_allowlist(self):
        self.manifest['toolbox']['items'][0]['view']['renderer'] = 'html'
        self.assertTrue(toolbox_errors(self.manifest['toolbox']))

    def test_payload_files_are_required(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'bin').mkdir()
            (root / 'bin/noop').write_text('#!/bin/sh\nexit 0\n')
            (root / 'bin/noop').chmod(0o755)
            errors = Validator(self.manifest, root).validate()
            self.assertTrue(any('page' in error for error in errors))
            self.assertTrue(any('packaged regular file' in error for error in errors))
            (root / 'web').mkdir()
            (root / 'web/page.js').write_text('/* bundled native page */')
            (root / 'web/tool.js').write_text('/* bundled native tool */')
            self.assertEqual(Validator(self.manifest, root).validate(), [])


if __name__ == '__main__':
    unittest.main()
