from __future__ import annotations

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "sdad_evidence.py"
spec = importlib.util.spec_from_file_location("evidence_collector", SCRIPT)
collector = importlib.util.module_from_spec(spec)
spec.loader.exec_module(collector)


class EvidenceCollectorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve()
        (self.root / "source.txt").write_text("original", encoding="utf-8")
        (self.root / "sdad-state.yaml").write_text("version: 2\n", encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def run_capture(self, code="print('ok')", **options):
        arguments = dict(project=self.root, output="receipt.json", files=["source.txt"],
                         argv=[sys.executable, "-c", code], packet="P1", requirement="R1", scope="fixture check", timeout=10)
        arguments.update(options)
        return collector.collect(**arguments)

    def test_real_pass_records_identity_without_control_writes_and_logs_opt_in(self):
        state = (self.root / "sdad-state.yaml").read_bytes()
        receipt = self.run_capture()
        self.assertEqual(receipt["outcome"], "passed")
        self.assertEqual(receipt["exit_code"], 0)
        self.assertEqual(receipt["source_stability"], "stable")
        self.assertEqual(receipt["sources"][0]["before"]["sha256"], hashlib.sha256(b"original").hexdigest())
        self.assertEqual(receipt["log"]["bytes"], 0)
        self.assertTrue(receipt["log"]["truncated"])
        self.assertTrue(receipt["log"]["complete"])
        self.assertEqual((self.root / "sdad-state.yaml").read_bytes(), state)
        self.assertEqual(json.loads((self.root / "receipt.json").read_text()), receipt)
        self.assertEqual({p.name for p in self.root.iterdir()}, {"source.txt", "sdad-state.yaml", "receipt.json", "receipt.json.log"})

    def test_failure_and_bounded_binary_output_are_preserved(self):
        receipt = self.run_capture("import os; os.write(1,b'x'*100000); raise SystemExit(7)", log_bytes=83)
        self.assertEqual((receipt["outcome"], receipt["exit_code"]), ("failed", 7))
        data = (self.root / "receipt.json.log").read_bytes()
        self.assertEqual(data, b"x" * 83)
        self.assertEqual(receipt["log"]["total_bytes"], 100000)
        self.assertEqual(receipt["log"]["sha256"], hashlib.sha256(data).hexdigest())

    def test_timeout_kills_descendants_that_hold_output_open(self):
        child = "import time; from pathlib import Path; time.sleep(2); Path('escaped.txt').write_text('bad')"
        receipt = self.run_capture(f"import subprocess,sys,time; subprocess.Popen([sys.executable,'-c',{child!r}]); time.sleep(10)", timeout=0.5)
        self.assertEqual(receipt["outcome"], "timeout")
        self.assertIsNone(receipt["exit_code"])
        self.assertTrue(receipt["log"]["complete"])
        time.sleep(2)
        self.assertFalse((self.root / "escaped.txt").exists())

    def test_normal_exit_also_cleans_up_descendants(self):
        child = "import time; from pathlib import Path; time.sleep(1); Path('escaped.txt').write_text('bad')"
        receipt = self.run_capture(f"import subprocess,sys; subprocess.Popen([sys.executable,'-c',{child!r}])")
        self.assertEqual(receipt["outcome"], "passed")
        time.sleep(1.1)
        self.assertFalse((self.root / "escaped.txt").exists())

    def test_missing_executable_and_interruption_remain_failed_observations(self):
        receipt = self.run_capture(argv=[str(self.root / "missing-executable")])
        self.assertEqual(receipt["outcome"], "start_failed")
        with patch.object(collector.subprocess, "Popen", side_effect=KeyboardInterrupt):
            receipt = self.run_capture(output="interrupted.json")
        self.assertEqual(receipt["outcome"], "interrupted")

    def test_changes_and_unreadable_sources_are_not_stable(self):
        receipt = self.run_capture("from pathlib import Path; Path('source.txt').write_text('changed')")
        self.assertEqual(receipt["source_stability"], "changed")
        receipt = self.run_capture(output="missing.json", files=["missing.txt"])
        self.assertEqual(receipt["source_stability"], "unknown")

    def test_existing_output_or_log_never_overwritten_or_command_run(self):
        for name in ("occupied.json", "occupied-log.json.log"):
            (self.root / name).write_bytes(b"keep")
        for output in ("occupied.json", "occupied-log.json"):
            with self.assertRaises(ValueError):
                self.run_capture("from pathlib import Path; Path('unexpected').touch()", output=output)
        self.assertFalse((self.root / "unexpected").exists())
        self.assertEqual((self.root / "occupied-log.json.log").read_bytes(), b"keep")

    def test_paths_overlap_sensitive_and_oversize_are_bounded(self):
        for output, files in (("source.txt", ["source.txt"]), ("source.json", ["source.json"]), ("../escape.json", ["source.txt"]), ("x.json", [".env"]), ("x.json", ["../out"]), ("x.json", ["source.txt", "SOURCE.TXT"])):
            with self.subTest(output=output, files=files), self.assertRaises(ValueError):
                self.run_capture(output=output, files=files)
        (self.root / "large").write_bytes(b"x" * (collector.MAX_FILE_BYTES + 1))
        receipt = self.run_capture(files=["large"])
        self.assertEqual(receipt["source_stability"], "unknown")

    def test_windows_aliases_and_device_paths_rejected_before_execution(self):
        for source in ("receipt.json.", "receipt.json ", "NUL.txt", "CON", "com1.json"):
            with self.subTest(source=source), self.assertRaises(ValueError):
                self.run_capture(files=[source])
        self.assertFalse((self.root / "receipt.json").exists())

    def test_symlink_rejected_without_output(self):
        try:
            (self.root / "link").symlink_to(self.root / "source.txt")
        except OSError:
            self.skipTest("Symlink privilege unavailable")
        with self.assertRaises(ValueError):
            self.run_capture(files=["link"])
        self.assertFalse((self.root / "receipt.json").exists())

    def test_cli_argv_is_not_shell_expanded(self):
        command = [sys.executable, str(SCRIPT), "--project", str(self.root), "--output", "cli.json", "--file", "source.txt", "--packet", "P", "--requirement", "R", "--scope", "literal argv", "--log-bytes", "100", "--", sys.executable, "-c", "import sys; print(sys.argv[1])", "literal; & echo not-a-command"]
        result = subprocess.run(command, capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.root / "cli.json.log").read_text().strip(), "literal; & echo not-a-command")

    def test_empty_executable_is_rejected_before_reservation_or_launch(self):
        before = {path.name: path.read_bytes() for path in self.root.iterdir() if path.is_file()}
        with patch.object(collector.subprocess, "Popen", side_effect=AssertionError("Empty executable must not launch")), self.assertRaises(ValueError):
            self.run_capture(argv=[""])
        command = [sys.executable, str(SCRIPT), "--project", str(self.root), "--output", "empty.json", "--file", "source.txt",
                   "--packet", "P1", "--requirement", "R1", "--scope", "empty executable", "--", ""]
        result = subprocess.run(command, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertIn("Command argv is missing", result.stderr)
        self.assertEqual({path.name: path.read_bytes() for path in self.root.iterdir() if path.is_file()}, before)

    def test_empty_later_argument_is_preserved_as_valid_command_metadata(self):
        receipt = self.run_capture(argv=[sys.executable, "-c", "import sys; print(repr(sys.argv[1]))", ""], log_bytes=32)
        self.assertEqual(receipt["outcome"], "passed")
        self.assertEqual(receipt["command"]["argv"][-1], "")
        self.assertEqual((self.root / "receipt.json.log").read_text().strip(), "''")
        self.assertEqual(collector._validate_connection_receipt(self.root, "receipt.json", receipt), receipt)


if __name__ == "__main__":
    unittest.main()
