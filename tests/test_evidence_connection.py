from __future__ import annotations

import copy
from contextlib import redirect_stderr, redirect_stdout
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from test_evidence_receipts import SCRIPT, collector


STATE = """version: 2
updated: 2026-09-20
scale: standard
execution_scope: packet
active_spec: SPEC.md
active_packet:
  id: P1
  objective: Example
  status: in_progress
validation_for: P1
owner_gates: []
validation:
  - command: python check.py
    proves: Selected behavior
routed_docs: [] # Preserve this note
"""


class EvidenceConnectionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve()
        (self.root / "source.txt").write_bytes(b"source")
        self.state_path = self.root / "sdad-state.yaml"
        self.state_path.write_bytes(STATE.encode())
        digest = hashlib.sha256(b"source").hexdigest()
        self.receipt = {
            "schema": collector.SCHEMA, "version": 1, "id": "test-record", "packet": "P1",
            "requirement": "R1", "scope": "Example", "cwd": ".",
            "command": {"argv": ["python", "check.py"], "platform": "Windows", "python_version": "3.13"},
            "started_at": "2026-09-20T01:00:00Z", "ended_at": "2026-09-20T01:00:01Z",
            "outcome": "failed", "exit_code": 1, "source_stability": "stable",
            "sources": [{"path": "source.txt", "before": {"sha256": digest, "size": 6}, "after": {"sha256": digest, "size": 6}, "error": None}],
            "log": {"path": "receipt.json.log", "sha256": hashlib.sha256(b"").hexdigest(), "bytes": 0, "total_bytes": 0, "truncated": False, "complete": True},
            "limits": ["Unsigned observation"],
        }
        self.write_receipt()
        (self.root / "receipt.json.log").write_bytes(b"")

    def tearDown(self):
        self.temp.cleanup()

    def write_receipt(self, value=None, name="receipt.json"):
        (self.root / name).write_text(json.dumps(self.receipt if value is None else value), encoding="utf-8")

    def fingerprint(self):
        return {p.relative_to(self.root).as_posix(): p.read_bytes() if p.is_file() else None for p in self.root.rglob("*")}

    def preview(self, name="receipt.json"):
        before = self.fingerprint()
        try:
            with patch.object(collector.subprocess, "Popen", side_effect=AssertionError("Preview executed a command")):
                return collector.preview_connection(project=self.root, receipt=name)
        finally:
            self.assertEqual(self.fingerprint(), before)

    def apply_suggestion_in_memory(self, result):
        edit = result["suggestion"]
        lines = self.state_path.read_bytes().decode().splitlines(keepends=True)
        index = edit["start_line"] - 1
        self.assertEqual(lines[index:index + edit["delete_count"]], edit["expected_lines"])
        return "".join(lines[:index] + edit["replacement_lines"] + lines[index + edit["delete_count"]:])

    def test_empty_routes_have_minimal_quoted_suggestion_without_writes_or_execution(self):
        result = self.preview()
        self.assertEqual(result["registration"], "missing")
        self.assertEqual(result["state_sha256"], hashlib.sha256(self.state_path.read_bytes()).hexdigest())
        self.assertEqual(self.apply_suggestion_in_memory(result), STATE.replace("routed_docs: [] # Preserve this note\n", 'routed_docs: # Preserve this note\n  - "receipt.json"\n'))
        # Failed execution receipts remain eligible; registration is not a pass.
        self.assertEqual(result["receipt_packet"], "P1")

    def test_existing_routes_comments_crlf_and_historical_packet_are_preserved(self):
        original = STATE.replace("routed_docs: [] # Preserve this note", "routed_docs:\n  - 'docs/a.md' # Keep A\n  # Keep adjacent note\n  - docs/b.md\n# End note").replace("\n", "\r\n")
        self.state_path.write_bytes(original.encode())
        self.receipt["packet"] = "OLD"
        name = "review #1's [check].json"
        self.write_receipt(name=name)
        result = self.preview(name)
        expected = original.replace("  - docs/b.md\r\n", '  - docs/b.md\r\n  - "review #1\'s [check].json"\r\n')
        self.assertEqual(self.apply_suggestion_in_memory(result), expected)
        self.assertEqual((result["current_packet"], result["receipt_packet"]), ("P1", "OLD"))

    def test_already_registered_returns_no_duplicate_proposal(self):
        self.state_path.write_text(STATE.replace("routed_docs: [] # Preserve this note", "routed_docs:\n  - 'receipt.json' # Existing"), encoding="utf-8")
        result = self.preview()
        self.assertEqual(result["registration"], "already_registered")
        self.assertIsNone(result["suggestion"])

    def test_missing_unsafe_oversized_and_linked_paths_have_no_proposal(self):
        for name in ("missing.json", "../receipt.json", ".env.json", "NUL.json", "receipt.json."):
            with self.subTest(name=name), self.assertRaises((OSError, ValueError)):
                self.preview(name)
        (self.root / "large.json").write_bytes(b" " * (collector.MAX_RECEIPT_BYTES + 1))
        with self.assertRaises(ValueError): self.preview("large.json")
        os.link(self.root / "receipt.json", self.root / "linked.json")
        with self.assertRaises(ValueError): self.preview("linked.json")

    def test_malformed_receipts_including_registered_records_have_no_proposal(self):
        mutations = [lambda v: v.update(extra=True), lambda v: v.update(version=True),
                     lambda v: v.update(outcome="passed"), lambda v: v.update(exit_code=True),
                     lambda v: v.update(source_stability="changed"), lambda v: v.update(cwd=[]),
                     lambda v: v["sources"][0].update(path="../outside"),
                     lambda v: v["log"].update(path="source.txt"),
                     lambda v: v["log"].update(truncated=True), lambda v: v.update(ended_at="not a date")]
        self.state_path.write_text(STATE.replace("routed_docs: [] # Preserve this note", "routed_docs:\n  - receipt.json"), encoding="utf-8")
        for mutate in mutations:
            value = copy.deepcopy(self.receipt)
            mutate(value)
            self.write_receipt(value)
            with self.assertRaises(ValueError): self.preview()
        for raw in ('{"schema":1,"schema":2}', '{bad json', '{"schema":"sdad.verification-receipt","version":1,"capture_incomplete":true}'):
            (self.root / "receipt.json").write_text(raw, encoding="utf-8")
            with self.assertRaises(ValueError): self.preview()

    def test_invalid_missing_or_oversized_state_has_no_proposal(self):
        for text in ("version: 2\n", STATE.replace("version: 2", "version: 3"), STATE + "routed_docs: []\n", STATE.replace("status: in_progress", "status: evidence_ready"), STATE.replace("routed_docs: []", "routed_docs: not-a-list"), " " * (collector.MAX_STATE_BYTES + 1)):
            self.state_path.write_bytes(text.encode())
            with self.assertRaises(ValueError): self.preview()
        self.state_path.unlink()
        with self.assertRaises(OSError): self.preview()

    def test_no_final_newline_is_handled_and_state_digest_changes_after_edit(self):
        self.state_path.write_bytes(STATE.rstrip("\n").encode())
        first = self.preview()
        proposed = self.apply_suggestion_in_memory(first)
        self.state_path.write_bytes(proposed.encode())
        second = self.preview()
        self.assertEqual(second["registration"], "already_registered")
        self.assertNotEqual(first["state_sha256"], second["state_sha256"])

    def test_bom_and_first_position_routed_docs_are_preserved(self):
        original = "\ufeffrouted_docs: [] # First key\r\n" + STATE.replace("routed_docs: [] # Preserve this note\n", "").replace("\n", "\r\n")
        self.state_path.write_bytes(original.encode())
        result = self.preview()
        self.assertEqual(self.apply_suggestion_in_memory(result), original.replace("routed_docs: [] # First key\r\n", 'routed_docs: # First key\r\n  - "receipt.json"\r\n'))

    def test_connection_rejects_env_prefix_for_receipt_cwd_sources_and_log(self):
        name = ".envcache.json"
        self.write_receipt(name=name)
        with self.assertRaises(ValueError): self.preview(name)
        mutations = [lambda v: v.update(cwd=".envcache"),
                     lambda v: v["sources"][0].update(path="nested/.envcache/source.txt"),
                     lambda v: v["log"].update(path=".envcache.log")]
        for mutate in mutations:
            value = copy.deepcopy(self.receipt)
            mutate(value)
            self.write_receipt(value)
            with self.assertRaises(ValueError): self.preview()
        # Keep directory semantics: a normal existing command directory is valid.
        (self.root / "work").mkdir()
        value = copy.deepcopy(self.receipt)
        value["cwd"] = "work"
        self.write_receipt(value)
        self.assertEqual(self.preview()["registration"], "missing")

    def test_existing_and_proposed_state_must_fit_inspector_byte_and_line_budgets(self):
        count = len(STATE.splitlines())
        for extra in (collector.MAX_STATE_LINES - count, collector.MAX_STATE_LINES - count + 1):
            self.state_path.write_bytes((STATE + "# preserved\n" * extra).encode())
            with self.assertRaises(ValueError): self.preview()
        original = STATE + "# preserved\n" * (collector.MAX_STATE_LINES - count - 1)
        self.state_path.write_bytes(original.encode())
        result = self.preview()
        self.assertEqual(len(self.apply_suggestion_in_memory(result).splitlines()), collector.MAX_STATE_LINES)
        padding = collector.MAX_STATE_BYTES - len(STATE.encode()) - 2
        self.state_path.write_bytes((STATE + "#" + "x" * padding + "\n").encode())
        self.assertEqual(self.state_path.stat().st_size, collector.MAX_STATE_BYTES)
        with self.assertRaises(ValueError): self.preview()

    def test_preview_cli_rejects_collection_flags_and_has_empty_stdout_on_error(self):
        base = ["--project", str(self.root), "--preview-connection", "receipt.json"]
        for tail in (["--output", "new.json"], ["--cwd", "."], ["--timeout", "300"], ["--", "python", "check.py"]):
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
                collector.main(base + tail)
            self.assertEqual(caught.exception.code, 2)
            self.assertEqual(stdout.getvalue(), "")
        with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()):
            self.assertEqual(collector.main(["--project", str(self.root), "--preview-connection", "missing.json"]), 2)
        self.assertEqual(stdout.getvalue(), "")

    def register_receipt(self):
        self.state_path.write_bytes(self.apply_suggestion_in_memory(self.preview()).encode())

    def test_review_separates_validation_plan_from_run_packet_and_outcome(self):
        self.register_receipt()
        template = self.state_path.read_text(encoding="utf-8")
        for current, plan, recorded, relation, run in (
            ("P1", "P1", "P1", "matched", "current"),
            ("P1", "P2", "P1", "mismatch", "current"),
            ("P1", "P2", "P2", "mismatch", "historical"),
            ("001", "001", "1", "matched", "historical"),
            ("001", "1", "001", "mismatch", "current"),
        ):
            with self.subTest(current=current, plan=plan, recorded=recorded):
                state = template.replace("id: P1", f"id: {current}").replace("validation_for: P1", f"validation_for: {plan}")
                self.state_path.write_text(state, encoding="utf-8")
                self.write_receipt(dict(self.receipt, packet=recorded, outcome="passed", exit_code=0))
                before = self.fingerprint()
                result = collector.review_receipt(project=self.root, receipt="receipt.json")
                self.assertEqual((result["validation_for"], result["validation_relation"]), (plan, relation))
                self.assertEqual((result["current_packet"], result["packet_relation"]), (current, run))
                self.assertEqual((result["outcome"], result["files_since_run"]), ("passed", "matched"))
                self.assertEqual(self.fingerprint(), before)

    def test_review_requires_an_exact_route_before_reading_receipt_and_rejects_execution(self):
        base = ["--project", str(self.root), "--review-receipt", "receipt.json"]
        with patch.object(collector, "_read_receipt", side_effect=AssertionError("Read unregistered receipt")):
            with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()) as output:
                self.assertEqual(collector.main(base), 2)
                self.assertEqual(output.getvalue(), "")
        self.register_receipt()
        for tail in (["--preview-connection", "receipt.json"], ["--output", "new.json"], ["--", "python", "check.py"]):
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
                collector.main(base + tail)
            self.assertEqual(caught.exception.code, 2)

    def test_review_json_keeps_utf8_compact_and_falls_back_for_non_utf8_streams(self):
        self.write_receipt(dict(self.receipt, requirement="내보내기", scope="주문 2건 및 Ω", limits=["\ud800"]))
        self.register_receipt()
        base = ["--project", str(self.root), "--review-receipt", "receipt.json"]
        before = self.fingerprint()
        for encoding in ("utf-8", "cp949", "ascii"):
            with self.subTest(encoding=encoding):
                buffer = io.BytesIO()
                with io.TextIOWrapper(buffer, encoding=encoding, errors="strict", newline="\n") as out:
                    with redirect_stdout(out):
                        self.assertEqual(collector.main(base), 0)
                    out.flush()
                    raw = buffer.getvalue()
                result = json.loads(raw)
                self.assertEqual(result["requirement"], "내보내기")
                self.assertEqual(result["scope"], "주문 2건 및 Ω")
                self.assertEqual(result["recorded_limits"], ["\ud800"])
                self.assertNotIn(b'": ', raw)
                if encoding == "utf-8":
                    self.assertIn("내보내기".encode(), raw)
                else:
                    self.assertTrue(raw.isascii())
        self.assertEqual(before, self.fingerprint())

    def test_review_preserves_historical_pass_with_mixed_sources_and_changed_partial_log(self):
        self.receipt.update(packet="P0", outcome="passed", exit_code=0, requirement="내보내기")
        self.receipt["command"]["argv"] = ["never-echo-or-run"]
        self.receipt["sources"].append(dict(self.receipt["sources"][0], path="missing.txt"))
        self.receipt["log"].update(total_bytes=100, truncated=True, complete=False)
        self.write_receipt()
        self.register_receipt()
        (self.root / "source.txt").write_bytes(b"edited")
        (self.root / "receipt.json.log").write_bytes(b"not-the-recorded-log")
        before = self.fingerprint()
        run = subprocess.run([sys.executable, str(SCRIPT), "--project", str(self.root),
                              "--review-receipt", "receipt.json"], capture_output=True, timeout=10)
        self.assertEqual(run.returncode, 0, run.stderr)
        result = json.loads(run.stdout)
        self.assertEqual(result["requirement"], "내보내기")
        self.assertEqual((result["packet_relation"], result["outcome"]), ("historical", "passed"))
        self.assertEqual([s["match"] for s in result["sources"]], ["changed", "unknown"])
        self.assertEqual(result["log_match"], "changed")
        self.assertTrue(result["log"]["truncated"])
        self.assertFalse(result["log"]["complete"])
        self.assertNotIn(b"never-echo-or-run", run.stdout)
        self.assertNotIn(b"not-the-recorded-log", run.stdout)
        self.assertEqual(self.fingerprint(), before)

    def test_review_budget_exhaustion_keeps_later_source_unknown(self):
        self.receipt["sources"].append(dict(self.receipt["sources"][0], path="second.txt"))
        (self.root / "second.txt").write_bytes(b"source")
        self.write_receipt()
        self.register_receipt()
        with patch.object(collector, "MAX_REVIEW_SOURCE_BYTES", 6):
            result = collector.review_receipt(project=self.root, receipt="receipt.json")
        self.assertEqual([s["match"] for s in result["sources"]], ["matched", "unknown"])
        self.assertEqual(result["source_match"], "unknown")

    def test_review_keeps_recorded_outcome_when_files_become_unsafe(self):
        self.register_receipt()
        (self.root / "source.txt").unlink()
        (self.root / "source.txt").mkdir()
        os.link(self.root / "receipt.json.log", self.root / "alias.log")
        result = collector.review_receipt(project=self.root, receipt="receipt.json")
        self.assertEqual((result["outcome"], result["source_match"], result["log_match"]),
                         ("failed", "unknown", "unknown"))
        with self.assertRaises(ValueError):
            self.preview()

    def test_review_rejects_replaced_state_or_receipt_during_comparison(self):
        self.register_receipt()
        original_read = collector._bounded_read
        for replaced in ("sdad-state.yaml", "receipt.json"):
            def replace_during_read(root, path, maximum):
                if path == "source.txt":
                    with (root / replaced).open("ab") as stream:
                        stream.write(b"\n")
                return original_read(root, path, maximum)

            with self.subTest(replaced=replaced), patch.object(collector, "_bounded_read", replace_during_read):
                with self.assertRaisesRegex(ValueError, "changed during review"):
                    collector.review_receipt(project=self.root, receipt="receipt.json")

    def test_standalone_preview_creates_no_bytecode_inside_project(self):
        scripts = self.root / "scripts"
        package = scripts / "sdad_validator"
        package.mkdir(parents=True)
        shutil.copy2(SCRIPT, scripts / SCRIPT.name)
        for name in ("__init__.py", "state_contract.py"):
            shutil.copy2(SCRIPT.parent / "sdad_validator" / name, package / name)
        before = self.fingerprint()
        result = subprocess.run([sys.executable, str(scripts / SCRIPT.name), "--project", str(self.root), "--preview-connection", "receipt.json"], capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["registration"], "missing")
        self.assertEqual(self.fingerprint(), before)


if __name__ == "__main__":
    unittest.main()
