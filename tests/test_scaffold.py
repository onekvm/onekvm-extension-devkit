"""Exercise tools/onekvm-ext without a build container or a device.

Run from the repository root: make test
"""

import base64
import filecmp
import gzip
import hashlib
import importlib.machinery
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools/onekvm-ext"
sys.path.insert(0, str(ROOT / "skills/onekvm-extension-create/scripts"))
from validate_manifest import Validator  # noqa: E402


def load_tool():
    loader = importlib.machinery.SourceFileLoader("onekvm_ext", str(TOOL))
    spec = importlib.util.spec_from_loader("onekvm_ext", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def run(*arguments, cwd=None, env=None, stdin=None):
    return subprocess.run([*map(str, arguments)], cwd=cwd, env=env, input=stdin,
                          text=True, capture_output=True, check=False)


# pack signs every package.
needs_gpg = unittest.skipIf(shutil.which("gpg") is None, "pack needs GnuPG")


class ScaffoldTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="onekvm-ext-test-")
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        # pack signs its packages: keep the test key out of the user's home.
        os.environ["ONEKVM_EXT_HOME"] = str(self.directory / "keys")
        self.addCleanup(os.environ.pop, "ONEKVM_EXT_HOME", None)
        if shutil.which("gpgconf"):
            self.addCleanup(subprocess.run, ["gpgconf", "--homedir", str(self.directory / "keys/gnupg"), "--kill", "all"],
                            capture_output=True, check=False)

    def new(self, name, *options):
        target = self.directory / name
        result = run(TOOL, "new", target, "--no-git", *options)
        self.assertEqual(result.returncode, 0, result.stderr)
        return target

    def check(self, target):
        result = run(TOOL, "check", target)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def stage(self, target, *make_arguments):
        stage = self.directory / f"stage-{target.name}"
        result = run("make", "-s", "-C", target, "install", f"DESTDIR={stage}", "PREFIX=/ext",
                     "VERSION=0.1.0", "ARCH=x86_64", f"BUILD_DIR={self.directory / ('build-' + target.name)}",
                     *make_arguments)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        root = stage / "ext"
        manifest = json.loads((root / "manifest.json").read_text())
        self.assertEqual(Validator(manifest, root).validate(), [])
        return root, manifest

    def exercise_methods(self, program):
        data = self.directory / f"data-{program.parent.parent.name}"
        config = self.directory / f"config-{program.parent.parent.name}"
        data.mkdir()
        config.mkdir()
        env = {**os.environ, "ONEKVM_EXTENSION_DATA": str(data), "ONEKVM_EXTENSION_CONFIG": str(config)}

        def call(method):
            result = run(program, method, env=env, stdin="{}")
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)["count"]

        self.assertEqual([call("status"), call("increment"), call("increment")], [0, 1, 2])
        (config / "config.json").write_text('{"step": 3}')
        self.assertEqual(call("increment"), 5)
        self.assertEqual([call("reset"), call("status")], [0, 0])
        result = run(program, "unknown", env=env, stdin="{}")
        self.assertNotEqual(result.returncode, 0)

    def fake_screen_bundle(self):
        bundle = self.directory / "screen-bundle"
        bundle.mkdir(exist_ok=True)
        for name in ("main.vue-vapor.js", "main.vue-vapor.pak"):
            (bundle / name).write_bytes(b"x")
        # ICO1: magic, little-endian width and height, RGB565 pixels, alpha bytes.
        size = 64
        (bundle / "icon.bin").write_bytes(b"ICO1" + struct.pack("<HH", size, size)
                                          + b"\0\0" * size * size + b"\xff" * size * size)
        return bundle

    def test_shell_extension_with_screen_app(self):
        target = self.new("onekvm-extension-weather", "--name", "Weather", "--name-zh", "天气",
                          "--name-zh-tw", "天氣", "--screen-app")
        self.check(target)
        manifest = json.loads((target / "manifest.json.in").read_text().replace("@VERSION@", "0.1.0")
                              .replace("@ARCH@", "x86_64"))
        app = manifest["contributions"][0]
        self.assertEqual(app["point"], "screen-display.app")
        self.assertEqual(app["data"]["i18n"], {"zh": "天气", "zh-TW": "天氣"})
        self.assertEqual(sorted(app["data"]["permissions"]["rpc"][0]["methods"]),
                         sorted(method["name"] for method in manifest["methods"]))
        messages = (target / "screen-app/src/messages.ts").read_text()
        for title in ("Weather", "天气", "天氣"):
            self.assertIn(f'title: "{title}"', messages)
        recipe = next((target / "oe-recipes").glob("recipes-*/*/*.bb")).read_text()
        self.assertIn("inherit onekvm-extension onekvm-screen-app", recipe)
        self.assertIn("oe_runmake -C ${S} install", recipe)
        root, _ = self.stage(target, f"SCREEN_APP_DIR={self.fake_screen_bundle()}")
        self.assertTrue((root / "screen-app/icon.bin").is_file())
        self.exercise_methods(root / "bin/weather")

    def test_c_extension_builds_without_warnings(self):
        if shutil.which(os.environ.get("CC", "cc")) is None:
            self.skipTest("no C compiler")
        target = self.new("onekvm-extension-counter", "--backend", "c")
        self.check(target)
        self.assertFalse((target / "screen-app").exists())
        recipe = next((target / "oe-recipes").glob("recipes-*/*/*.bb")).read_text()
        self.assertNotIn("onekvm-screen-app", recipe)
        root, manifest = self.stage(target, "CFLAGS=-O2 -Werror")
        self.assertNotIn("contributions", manifest)
        self.exercise_methods(root / "bin/counter")

    def test_check_reports_mismatched_license_and_titles(self):
        target = self.new("onekvm-extension-broken", "--screen-app")
        license_file = target / "LICENSE"
        license_file.write_text(license_file.read_text() + "\nchanged\n")
        result = run(TOOL, "check", target)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("LICENSE", result.stdout + result.stderr)
        target = self.new("onekvm-extension-title", "--screen-app", "--name-zh", "天气")
        self.check(target)
        messages = target / "screen-app/src/messages.ts"
        messages.write_text(messages.read_text().replace('title: "天气"', 'title: "天"'))
        result = run(TOOL, "check", target)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("天气", result.stdout + result.stderr)

    def test_new_refuses_invalid_ids_and_existing_directories(self):
        result = run(TOOL, "new", self.directory / "x", "--id", "Bad_ID", "--no-git")
        self.assertNotEqual(result.returncode, 0)
        existing = self.directory / "onekvm-extension-used"
        existing.mkdir()
        (existing / "file").write_text("")
        result = run(TOOL, "new", existing, "--no-git")
        self.assertNotEqual(result.returncode, 0)

    def test_hello_example_matches_the_scaffold(self):
        target = self.new("hello", "--id", "example-hello", "--name", "Hello", "--name-zh", "你好",
                          "--name-zh-tw", "你好", "--backend", "sh", "--screen-app",
                          "--author", "OneKVM contributors",
                          "--homepage", "https://github.com/onekvm/onekvm-extension-devkit",
                          "--git-uri", "git://github.com/onekvm/onekvm-extension-devkit.git;protocol=https;branch=main")
        example = ROOT / "examples/hello"
        generated = sorted(str(path.relative_to(target)) for path in target.rglob("*") if path.is_file())
        committed = sorted(str(path.relative_to(example)) for path in example.rglob("*")
                           if path.is_file() and "dist" not in path.parts)
        self.assertEqual(generated, committed)
        for relative in generated:
            if relative == "README.md":
                continue  # adapted to the devkit build
            if relative == "LICENSE":
                strip = lambda text: [line for line in text.splitlines() if not line.startswith("Copyright")]
                self.assertEqual(strip((target / relative).read_text()), strip((example / relative).read_text()))
                continue
            if relative.endswith(".bb"):
                # The generated copyright year also changes the recipe's license checksum.
                def recipe(root):
                    checksum = hashlib.md5((root / "LICENSE").read_bytes()).hexdigest()
                    text = (root / relative).read_text()
                    self.assertIn(f"file://LICENSE;md5={checksum}", text)
                    return text.replace(checksum, "@LICENSE_MD5@")

                self.assertEqual(recipe(target), recipe(example), relative)
                continue
            self.assertTrue(filecmp.cmp(target / relative, example / relative, shallow=False), relative)

    def test_register_writes_and_replaces_the_local_lock_line(self):
        distro = self.directory / "onekvm-distro"
        (distro / "mk").mkdir(parents=True)
        (distro / "mk/machines.mk").write_text("")
        (distro / "kas").mkdir()
        target = self.new("onekvm-extension-weather")
        run("git", "init", "-q", target)
        lock = distro / "kas/components-local.lock"
        result = run(TOOL, "register", target)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"weather|onekvm-extension-weather|file:///sources/onekvm-extension-weather|{'0' * 40}|"
                      "oe-recipes|onekvm-extension-weather\n", lock.read_text())
        env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@invalid",
               "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@invalid"}
        run("git", "-C", target, "add", "-A", env=env)
        self.assertEqual(run("git", "-C", target, "commit", "-qm", "initial", env=env).returncode, 0)
        commit = run("git", "-C", target, "rev-parse", "HEAD").stdout.strip()
        self.assertEqual(run(TOOL, "register", target).returncode, 0)
        lines = [line for line in lock.read_text().splitlines() if line and not line.startswith("#")]
        self.assertEqual(lines, [f"weather|onekvm-extension-weather|file:///sources/onekvm-extension-weather|"
                                 f"{commit}|oe-recipes|onekvm-extension-weather"])
        outside = self.directory / "elsewhere"
        outside.mkdir()
        moved = outside / "onekvm-extension-weather"
        shutil.copytree(target, moved)
        result = run(TOOL, "register", moved, "--distro", distro)
        self.assertNotEqual(result.returncode, 0)

    def test_new_rejects_files_and_control_characters(self):
        existing = self.directory / "onekvm-extension-file"
        existing.write_text("")
        result = run(TOOL, "new", existing, "--no-git")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("not an empty directory", result.stderr)
        result = run(TOOL, "new", self.directory / "onekvm-extension-badname", "--name", "Bad\nName", "--no-git")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("control characters", result.stderr)

    def test_descriptions_mention_the_screen_only_with_a_screen_app(self):
        for option, expected in (((), False), (("--screen-app",), True)):
            target = self.new(f"onekvm-extension-d{int(expected)}", *option)
            texts = (target / "manifest.json.in").read_text() + (target / "web/page.js").read_text()
            for word in ("screen", "屏幕", "螢幕"):
                self.assertEqual(word in texts.replace("screen-display", "").replace("screen-app", ""),
                                 expected, (option, word))

    def test_register_honours_the_lock_variable(self):
        distro = self.directory / "onekvm-distro"
        (distro / "mk").mkdir(parents=True)
        (distro / "mk/machines.mk").write_text("")
        target = self.new("onekvm-extension-weather")
        run("git", "init", "-q", target)
        lock = self.directory / "elsewhere.lock"
        result = run(TOOL, "register", target, env={**os.environ, "ONEKVM_LOCAL_COMPONENT_LOCK": str(lock)})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("weather|onekvm-extension-weather|", lock.read_text())
        self.assertFalse((distro / "kas/components-local.lock").exists())

    def test_logs_rejects_negative_line_counts_before_connecting(self):
        result = run(TOOL, "logs", "nobody@invalid.", "weather", "-n", "-2")
        self.assertEqual(result.returncode, 2)
        self.assertIn("0 or more", result.stderr)

    def test_package_identity_reads_ipk_and_ipks(self):
        tool = load_tool()
        control = io.BytesIO()
        with tarfile.open(fileobj=control, mode="w:gz") as archive:
            data = b"Package: onekvm-extension-weather\nVersion: 0.1.0-r0\nArchitecture: all\n"
            info = tarfile.TarInfo("./control")
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))
        members = [(b"debian-binary", b"2.0\n"), (b"control.tar.gz", control.getvalue()),
                   (b"data.tar.gz", gzip.compress(b""))]
        ar = b"!<arch>\n"
        for name, content in members:
            header = name.ljust(16) + b"0".ljust(12) + b"0".ljust(6) + b"0".ljust(6) + \
                b"100644".ljust(8) + str(len(content)).encode().ljust(10) + b"`\n"
            ar += header + content + (b"\n" if len(content) % 2 else b"")
        ipk = self.directory / "weather.ipk"
        ipk.write_bytes(ar)
        self.assertEqual(tool.package_identity(ipk), ("onekvm-extension-weather", "0.1.0-r0"))
        bundle = io.BytesIO()
        with tarfile.open(fileobj=bundle, mode="w:gz") as archive:
            data = json.dumps({"format": "onekvm-ipks", "version": 2, "root": "onekvm-extension-weather",
                               "packages": [{"file": "onekvm-extension-weather_0.2.0-r1_all.ipk",
                                             "sha256": "0" * 64}]}).encode()
            info = tarfile.TarInfo("bundle.json")
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))
        ipks = self.directory / "weather.ipks"
        ipks.write_bytes(bundle.getvalue())
        self.assertEqual(tool.package_identity(ipks), ("onekvm-extension-weather", "0.2.0-r1"))

    def pack(self, target, *options):
        return run(TOOL, "pack", target, "-o", self.directory / "out", *options)

    @needs_gpg
    def test_pack_builds_one_package_for_every_machine(self):
        target = self.new("onekvm-extension-notes", "--name", "Notes")
        result = self.pack(target, "--release")
        self.assertEqual(result.returncode, 0, result.stderr)
        # New extensions start with generous limits; a release is reminded to measure them.
        self.assertIn("resource_limits are still the development defaults", result.stderr)
        ipk = Path(result.stdout.strip())
        self.assertEqual(ipk.name, "onekvm-extension-notes_0.1.0-r0_all.ipk")
        tool = load_tool()
        self.assertEqual(tool.package_identity(ipk), ("onekvm-extension-notes", "0.1.0-r0"))
        data = ipk.read_bytes()
        members = tool.ar_members(data)
        self.assertEqual(list(members), ["debian-binary", "control.tar.gz", "data.tar.gz"])
        self.assertEqual(members["debian-binary"], b"2.0\n")
        with tarfile.open(fileobj=io.BytesIO(members["control.tar.gz"])) as archive:
            self.assertEqual(archive.getnames(), ["./control"])
            control = archive.extractfile("./control").read().decode()
        fields = dict(line.split(": ", 1) for line in control.splitlines())
        self.assertEqual(fields["Architecture"], "all")
        self.assertEqual(fields["Depends"], "onekvm-extension-host")
        self.assertEqual(fields["License"], "MIT")
        self.assertEqual(fields["X-OneKVM-Extension-Version"], "0.1.0")
        prefix = "./data/onekvm/apps/notes/0.1.0"
        with tarfile.open(fileobj=io.BytesIO(members["data.tar.gz"])) as archive:
            entries = archive.getmembers()
            manifest = json.load(archive.extractfile(prefix + "/manifest.json"))
        for entry in entries:
            name = entry.name.rstrip("/")
            self.assertTrue(name == prefix or name.startswith(prefix + "/") or prefix.startswith(name + "/"),
                            entry.name)
            self.assertEqual((entry.uid, entry.gid, entry.uname), (0, 0, "root"))
        modes = {entry.name: entry.mode for entry in entries}
        self.assertEqual(modes[prefix + "/bin/notes"], 0o755)
        self.assertEqual(modes[prefix + "/web/page.js"], 0o644)
        self.assertNotIn("architecture", manifest)
        self.assertEqual(json.loads(base64.b64decode(fields["X-OneKVM-Extension-Manifest"])), manifest)
        self.assertEqual(Validator(manifest, arch_independent=True).validate(), [])
        self.assertIn("missing required fields: architecture", Validator(manifest).validate())

    @needs_gpg
    def test_pack_gives_each_development_package_a_newer_version(self):
        target = self.new("onekvm-extension-notes")
        result = self.pack(target)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRegex(Path(result.stdout.strip()).name, r"^onekvm-extension-notes_0\.1\.0-r0\.local\d{17}_all\.ipk$")
        second = self.pack(target)
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertNotEqual(second.stdout, result.stdout)

    @needs_gpg
    def test_pack_refuses_what_needs_the_build_environment(self):
        result = self.pack(self.new("onekvm-extension-panel", "--screen-app"))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("compiled screen bundle", result.stderr)
        bare = self.directory / "bare"
        shutil.copytree(self.new("onekvm-extension-bare"), bare)
        (bare / "Makefile").unlink()
        result = self.pack(bare)
        self.assertIn("add a Makefile", result.stderr)
        if shutil.which(os.environ.get("CC", "cc")) is not None:
            result = self.pack(self.new("onekvm-extension-native", "--backend", "c"))
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("native programs", result.stderr)
        self.assertFalse((self.directory / "out").exists())

    def fake_pnpm(self):
        """Build web/dist/page.js from web/src/main.js without downloading dependencies."""
        bin_dir = self.directory / "fake-pnpm"
        bin_dir.mkdir(exist_ok=True)
        pnpm = bin_dir / "pnpm"
        pnpm.write_text('#!/bin/sh\necho "$*" >>"$PNPM_CALLS"\n'
                        'case "$*" in\n'
                        '  "install --frozen-lockfile") test -f pnpm-lock.yaml && mkdir -p node_modules ;;\n'
                        '  "run build:web") mkdir -p web/dist && cp web/src/main.js web/dist/page.js ;;\n'
                        '  *) exit 1 ;;\n'
                        'esac\n')
        pnpm.chmod(0o755)
        calls = self.directory / "pnpm-calls"
        return {**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}", "PNPM_CALLS": str(calls)}, calls

    @needs_gpg
    def test_vite_page_is_built_by_make_install(self):
        target = self.new("onekvm-extension-panel", "--vite")
        self.check(target)
        self.assertFalse((target / "web/page.js").exists())
        for name in ("package.json", "pnpm-lock.yaml", "vite.config.js", "web/src/main.js",
                     "web/src/Page.vue", "web/src/page.css"):
            self.assertTrue((target / name).is_file(), name)
        package = json.loads((target / "package.json").read_text())
        self.assertEqual(package["name"], "onekvm-extension-panel")
        self.assertRegex(package["packageManager"], r"^pnpm@\d+\.\d+\.\d+$")
        lock = (target / "pnpm-lock.yaml").read_text()
        self.assertIn("resolution: {integrity: sha512-", lock)
        self.assertNotIn("tarball:", lock)
        self.assertIn("/node_modules/", (target / ".gitignore").read_text())
        recipe = next((target / "oe-recipes").glob("recipes-*/*/*.bb")).read_text()
        self.assertIn("inherit onekvm-extension onekvm-web", recipe)
        self.assertIn("onekvm_web_build", recipe)
        self.assertIn("WEB_DIST=${ONEKVM_WEB_BUILD_DIR}/web/dist", recipe)
        self.assertIn("window.OneKVMPluginUI.v1.register('panel'", (target / "web/src/main.js").read_text())
        # The recipe builds the page itself and passes its output directory.
        built = self.directory / "web-build"
        built.mkdir()
        (built / "page.js").write_text("built by the recipe")
        root, _ = self.stage(target, f"WEB_DIST={built}")
        self.assertEqual((root / "web/page.js").read_text(), "built by the recipe")
        # pack runs make install, which builds the page with pnpm.
        env, calls = self.fake_pnpm()
        result = run(TOOL, "pack", target, "-o", self.directory / "out", "--release", env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(calls.read_text().splitlines(), ["install --frozen-lockfile", "run build:web"])
        tool = load_tool()
        members = tool.ar_members(Path(result.stdout.strip()).read_bytes())
        with tarfile.open(fileobj=io.BytesIO(members["data.tar.gz"])) as archive:
            page = archive.extractfile("./data/onekvm/apps/panel/0.1.0/web/page.js").read().decode()
        self.assertIn("register('panel'", page)

    def test_vite_reinstalls_only_when_dependency_inputs_change(self):
        target = self.new("onekvm-extension-panel", "--vite")
        env, calls = self.fake_pnpm()

        def build():
            result = run("make", "-s", "web/dist/page.js", cwd=target, env=env)
            self.assertEqual(result.returncode, 0, result.stderr)
            commands = calls.read_text().splitlines()
            calls.write_text("")
            return commands

        install_and_build = ["install --frozen-lockfile", "run build:web"]
        self.assertEqual(build(), install_and_build)
        self.assertEqual(build(), [])
        (target / "web/src/main.js").touch()
        self.assertEqual(build(), ["run build:web"])
        for name in ("package.json", "pnpm-lock.yaml"):
            (target / name).touch()
            self.assertEqual(build(), install_and_build)

    @needs_gpg
    def test_examples_without_native_code_pack(self):
        env, _ = self.fake_pnpm()
        tool = load_tool()
        expected = {
            "static-page": ("1.0.0", {"bin/onekvm-example-static-page", "manifest.json", "web/app.js",
                                      "web/index.html"}),
            "toolbox": ("0.1.1", {"bin/onekvm-example-toolbox", "manifest.json", "web/counter.js",
                                  "web/settings.js"}),
            "system-info": ("0.1.0", {"bin/onekvm-example-system-info", "manifest.json", "web/page.js"}),
        }
        for name, (version, files) in expected.items():
            with self.subTest(name):
                source = self.directory / "examples" / name
                shutil.copytree(ROOT / "examples" / name, source,
                                ignore=shutil.ignore_patterns("node_modules", "dist", "build"))
                result = run(TOOL, "pack", source, "-o", self.directory / "out", "--release", env=env)
                self.assertEqual(result.returncode, 0, result.stderr)
                members = tool.ar_members(Path(result.stdout.strip()).read_bytes())
                prefix = f"./data/onekvm/apps/example-{name}/{version}/"
                with tarfile.open(fileobj=io.BytesIO(members["data.tar.gz"])) as archive:
                    found = {entry.name.removeprefix(prefix) for entry in archive.getmembers()
                             if entry.isfile()}
                self.assertEqual(found, files)

    def test_vite_example_matches_the_template(self):
        example = ROOT / "examples/system-info"
        template = ROOT / "templates/web-vite"
        self.assertTrue(filecmp.cmp(example / "vite.config.js", template / "vite.config.js", shallow=False))
        for name in ("package.json", "pnpm-lock.yaml"):
            expected = (template / name).read_text().replace("__ID__", "example-system-info")
            self.assertEqual((example / name).read_text(), expected, name)

    def test_vite_scaffold_skips_local_template_builds(self):
        devkit = self.directory / "devkit"
        (devkit / "tools").mkdir(parents=True)
        shutil.copy2(TOOL, devkit / "tools")
        shutil.copy2(ROOT / "LICENSE", devkit)
        shutil.copytree(ROOT / "templates", devkit / "templates",
                        ignore=shutil.ignore_patterns("node_modules", "dist"))
        for name in ("node_modules/.pnpm/local/binary", "web/dist/page.js"):
            artifact = devkit / "templates/web-vite" / name
            artifact.parent.mkdir(parents=True)
            artifact.write_bytes(b"\xff")
        target = self.directory / "onekvm-extension-panel"
        result = run(devkit / "tools/onekvm-ext", "new", target, "--vite", "--no-git")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((target / "pnpm-lock.yaml").is_file())
        self.assertFalse((target / "node_modules").exists())
        self.assertFalse((target / "web/dist").exists())

    def test_check_wants_a_lockfile_and_the_web_class(self):
        target = self.new("onekvm-extension-panel", "--vite")
        (target / "pnpm-lock.yaml").unlink()
        (target / "package-lock.json").write_text("{}")
        recipe = next((target / "oe-recipes").glob("recipes-*/*/*.bb"))
        recipe.write_text(recipe.read_text().replace(" onekvm-web", ""))
        result = run(TOOL, "check", target)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("needs a committed pnpm-lock.yaml", result.stderr)
        self.assertIn("inherit onekvm-web", result.stderr)
        self.assertIn("needs a committed pnpm-lock.yaml", self.pack(target).stderr)

    def test_pack_adds_the_dependencies_the_host_requires(self):
        tool = load_tool()
        manifest = {"permissions": ["storage-transaction-write"], "stop_timeout_seconds": 5,
                    "runtime_identity": "dedicated"}
        self.assertEqual(tool.package_dependencies(manifest), [
            "onekvm-extension-host", "onekvm-extension-storage-transaction-write",
            "onekvm-extension-graceful-stop", "onekvm-extension-dedicated-account"])
        for ipc in ({"routes": [{"backend": "unix"}]}, {"services": [{"unit": "onekvm-test.service"}]}):
            self.assertEqual(tool.package_dependencies({**manifest, **ipc})[-1],
                             "onekvm-extension-dedicated-ipc")


if __name__ == "__main__":
    unittest.main()
