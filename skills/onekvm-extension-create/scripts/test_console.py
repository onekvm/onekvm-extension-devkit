"""Console startup declarations retain packaged-resource boundaries."""
import tempfile
from pathlib import Path
import unittest
from validate_manifest import console_errors as check

class ConsoleTests(unittest.TestCase):
    def test_console_only_browser_manifest(self):
        from copy import deepcopy
        from validate_manifest import Validator
        from test_browser_only import BrowserOnlyTests
        fixture = BrowserOnlyTests()
        fixture.setUp()
        manifest = deepcopy(fixture.manifest)
        manifest.pop('toolbox', None)
        manifest['console'] = {'entrypoint': 'web/console.js'}
        self.assertEqual(Validator(manifest).validate(), [])

    def test_declaration_and_paths(self):
        self.assertEqual(check({"entrypoint":"web/console.js"}), [])
        for value in [None, {}, {"entrypoint":"web/console.js","code":"alert(1)"},
                      {"entrypoint":"../console.js"}, {"entrypoint":"/web/console.js"},
                      {"entrypoint":"web/../console.js"}, {"entrypoint":"web/console.html"},
                      {"entrypoint":"web\\console.js"}, {"entrypoint":"web//console.js"}]:
            self.assertTrue(check(value), value)

    def test_payload_and_symlinks(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            value = {"entrypoint":"web/console.js"}
            self.assertTrue(check(value, root))
            (root / 'web').mkdir()
            file = root / 'web/console.js'
            file.write_text('/* bundled hook */')
            self.assertEqual(check(value, root), [])
            file.unlink()
            file.symlink_to('../other.js')
            (root / 'other.js').write_text('/* not a packaged regular entrypoint */')
            self.assertTrue(check(value, root))

if __name__ == '__main__':
    unittest.main()
