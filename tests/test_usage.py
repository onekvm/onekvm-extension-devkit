#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""onekvm-ext usage: cgroup counters of an extension's units and suggested limits.

The device script runs here with the local sh against a stand-in cgroup tree.
"""
import importlib.machinery
import importlib.util
import os
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools/onekvm-ext"
SHELL = ["busybox", "sh"] if shutil.which("busybox") else ["sh"]
HELPER = "onekvm-extension-notes@helper.service"


def load_tool():
    loader = importlib.machinery.SourceFileLoader("onekvm_ext_usage", str(TOOL))
    spec = importlib.util.spec_from_loader("onekvm_ext_usage", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def sample(now, usage, throttled=0, **values):
    counters = {"memory": 2_500_000, "tasks": 4, "files": 6, "oom": 0, "forks": 0,
                "memory_max": 33_554_432, "tasks_max": 32, **values}
    fields = " ".join(f"{key}={value}" for key, value in counters.items())
    return [f"t {now}\n", f"u {HELPER} usage={usage} throttled={throttled} {fields}\n"]


class UsageTests(unittest.TestCase):
    def setUp(self):
        self.tool = load_tool()

    def test_device_script_reads_the_unit_cgroup(self):
        with tempfile.TemporaryDirectory(prefix="onekvm-ext-usage-") as temp:
            unit = Path(temp) / HELPER
            (unit / "supervisor").mkdir(parents=True)
            files = {"cpu.stat": "usage_usec 310400\nuser_usec 1\nthrottled_usec 2500\n",
                     "memory.peak": "2551808\n", "pids.peak": "8\n", "memory.max": "33554432\n",
                     "pids.max": "32\n", "memory.events": "low 0\noom 1\noom_kill 1\n", "pids.events": "max 3\n",
                     "cgroup.procs": f"{os.getpid()}\n", "supervisor/cgroup.procs": ""}
            for name, text in files.items():
                (unit / name).write_text(text)
            script = self.tool.usage_script("notes", 0, temp)
            result = subprocess.run([*SHELL, "-c", script], capture_output=True, text=True, timeout=60, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        units = self.tool.parse_usage(result.stdout.splitlines(keepends=True))
        self.assertEqual(list(units), [HELPER])
        counters = units[HELPER].counters
        self.assertEqual({key: counters[key] for key in ("usage", "throttled", "memory", "tasks", "oom", "forks")},
                         {"usage": "310400", "throttled": "2500", "memory": "2551808", "tasks": "8",
                          "oom": "1", "forks": "3"})
        self.assertGreater(int(counters["files"]), 0)  # this test's own open files

    def test_short_methods_keep_the_minimum_quota(self):
        lines = sample(100.0, 245_000) + sample(101.0, 310_000) + sample(102.0, 310_000)
        units = self.tool.parse_usage(lines)
        self.assertEqual(units[HELPER].peak, 65_000)
        self.assertEqual(self.tool.suggest_limits(units),
                         {"memory_max": "8M", "cpu_quota": "25%", "tasks_max": 8, "limit_nofile": 16})
        report = self.tool.usage_report("notes", units)
        self.assertIn('"cpu_quota": "25%"', report)
        self.assertIn("needed 65 ms of CPU; at 25% that work takes about 260 ms", report)
        self.assertNotIn("reached", report)

    def test_busy_services_get_headroom(self):
        lines = sample(10.0, 0, memory=20_000_000, tasks=12, files=40)
        lines += sample(11.0, 600_000, memory=20_000_000, tasks=12, files=40)
        lines += sample(12.0, 900_000, memory=20_000_000, tasks=12, files=40)
        units = self.tool.parse_usage(lines)
        self.assertEqual(self.tool.suggest_limits(units),
                         {"memory_max": "29M", "cpu_quota": "90%", "tasks_max": 24, "limit_nofile": 80})

    def test_limits_that_were_reached_are_reported(self):
        lines = sample(1.0, 0, 0, tasks=32, forks=2, oom=1, memory=33_000_000)
        lines += sample(2.0, 200_000, 400_000, tasks=32, forks=2, oom=1, memory=33_000_000)
        report = self.tool.usage_report("notes", self.tool.parse_usage(lines))
        self.assertIn("reached tasks_max (32); starting a program failed 2 times.", report)
        self.assertIn("was killed once for using more than memory_max", report)
        self.assertIn("cpu_quota held notes back for 0.4 s", report)
        self.assertIn("raise them, deploy and measure again", report)

    def test_a_restart_does_not_count_as_negative_use(self):
        lines = sample(1.0, 500_000) + sample(2.0, 1_000) + sample(3.0, 51_000)
        units = self.tool.parse_usage(lines)
        self.assertEqual(units[HELPER].peak, 50_000)
        self.assertEqual(units[HELPER].busy, 50_000)

    def test_idle_extension_is_called_out(self):
        report = self.tool.usage_report("notes", self.tool.parse_usage(sample(1.0, 5) + sample(2.0, 5)))
        self.assertIn("notes used no CPU time", report)


class UsageCommandTests(unittest.TestCase):
    def run_usage(self, output, *arguments):
        with tempfile.TemporaryDirectory(prefix="onekvm-ext-usage-") as temp:
            bin_dir = Path(temp) / "bin"
            bin_dir.mkdir()
            (Path(temp) / "output").write_text(output)
            (bin_dir / "ssh").write_text(f'#!/bin/sh\ncat "{temp}/output"\n')
            (bin_dir / "ssh").chmod(0o755)
            env = {**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}"}
            return subprocess.run([TOOL, "usage", "root@192.0.2.10", *arguments], env=env, capture_output=True,
                                  text=True, timeout=60, check=False)

    def test_prints_the_table_and_the_suggestion(self):
        result = self.run_usage("".join(sample(1.0, 0) + sample(2.0, 65_000)), "notes", "--for", "5")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(HELPER, result.stdout)
        self.assertIn('"resource_limits": {"memory_max": "8M", "cpu_quota": "25%"', result.stdout)

    def test_ctrl_c_ends_early_with_a_report(self):
        with tempfile.TemporaryDirectory(prefix="onekvm-ext-usage-") as temp:
            bin_dir = Path(temp) / "bin"
            bin_dir.mkdir()
            (bin_dir / "ssh").write_text(
                f"#!/bin/sh\nn=0\nwhile :; do\n"
                f"  echo \"t $n.0\"; echo \"u {HELPER} usage=$((n * 30000)) throttled=0 memory=1000 tasks=2\"\n"
                "  n=$((n + 1)); sleep 0.2\ndone\n")
            (bin_dir / "ssh").chmod(0o755)
            env = {**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}"}
            process = subprocess.Popen([TOOL, "usage", "root@192.0.2.10", "notes", "--for", "600"], env=env,
                                       stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                       text=True, start_new_session=True)
            time.sleep(1.5)
            os.killpg(process.pid, signal.SIGINT)  # like Ctrl-C in a terminal
            stdout, stderr = process.communicate(timeout=60)
        self.assertEqual(process.returncode, 0, stderr)
        self.assertIn('"cpu_quota": "25%"', stdout)
        self.assertNotIn("Traceback", stderr)

    def test_extension_without_units(self):
        result = self.run_usage("t 1.0\nt 2.0\n", "notes")
        self.assertEqual(result.returncode, 1)
        self.assertIn("deploy and enable it first", result.stderr)

    def test_arguments_are_checked(self):
        self.assertEqual(self.run_usage("", "Bad_Id").returncode, 1)
        for value in ("2", "4000", "soon"):
            self.assertEqual(self.run_usage("", "notes", "--for", value).returncode, 2, value)


if __name__ == "__main__":
    unittest.main()
