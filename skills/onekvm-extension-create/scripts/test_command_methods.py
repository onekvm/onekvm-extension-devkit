import copy
import tempfile
import unittest
from pathlib import Path

from validate_manifest import Validator

MANIFEST = {
    "manifest_version": 1,
    "id": "example-counter",
    "i18n": {"default": {"name": "Counter", "description": "Counts presses."}},
    "version": "1.0.0",
    "api_version": 2,
    "architecture": "aarch64",
    "kind": "service",
    "permissions": [],
    "capabilities": [],
    "methods": [
        {"name": "status", "command": ["bin/counter", "status"]},
        {"name": "add", "command": ["bin/counter", "add"], "writes_userdata": True,
         "args": [{"name": "amount", "type": "integer", "required": True},
                  {"name": "token", "type": "string", "required": True, "secret": True},
                  {"name": "note", "type": "string", "required": False}],
         "timeout_seconds": 5},
    ],
    "settings_schema": {"type": "object", "additionalProperties": False, "properties": {}},
    "secret_fields": [],
    "resource_limits": {"memory_max": "8M", "cpu_quota": "5%", "tasks_max": 8, "limit_nofile": 32},
}


class CommandMethodTests(unittest.TestCase):
    def test_command_extension_needs_no_entrypoint_or_healthcheck(self):
        self.assertEqual(Validator(copy.deepcopy(MANIFEST)).validate(), [])

    def test_arguments_follow_the_host_protocol(self):
        for change in (
            lambda args: args.append({"name": "amount", "type": "integer", "required": False}),
            lambda args: args.append({"name": "later", "type": "integer", "required": True}),
            lambda args: args.append({"name": "flag", "type": "boolean", "required": True, "secret": True}),
            lambda args: args.append({"name": "Bad", "type": "string", "required": True}),
            lambda args: args.append({"name": "list", "type": "array", "required": True}),
            lambda args: args.append({"name": "missing", "type": "string"}),
        ):
            manifest = copy.deepcopy(MANIFEST)
            change(manifest["methods"][1]["args"])
            self.assertTrue(Validator(manifest).validate(), manifest["methods"][1]["args"][-1])

    def test_writes_userdata_is_boolean_and_needs_a_command(self):
        manifest = copy.deepcopy(MANIFEST)
        manifest["methods"][1]["writes_userdata"] = "yes"
        self.assertTrue(Validator(manifest).validate())
        manifest = copy.deepcopy(MANIFEST)
        manifest["permissions"] = ["opkg-admin"]
        self.assertTrue(any("write userdata" in error for error in Validator(manifest).validate()))

    def test_declared_healthcheck_is_still_validated(self):
        manifest = copy.deepcopy(MANIFEST)
        manifest["healthcheck"] = {"type": "exec", "command": ["bin/counter", "--health"], "timeout_seconds": 31}
        self.assertTrue(any("healthcheck" in error for error in Validator(manifest).validate()))

    def test_staged_method_commands_must_be_executable(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "bin").mkdir()
            program = root / "bin/counter"
            program.write_text("#!/bin/sh\n")
            self.assertTrue(any("executable" in error for error in Validator(copy.deepcopy(MANIFEST), root).validate()))
            program.chmod(0o755)
            self.assertEqual(Validator(copy.deepcopy(MANIFEST), root).validate(), [])


if __name__ == "__main__":
    unittest.main()
