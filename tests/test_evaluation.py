"""One opt-in comparison, using the existing v1 recorder and v2 route."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from test_evidence_connection import STATE
from test_evidence_receipts import SCRIPT, collector

sys.path.insert(0, str(SCRIPT.parent))
from sdad_validator.evaluation import evaluate


SPEC = """## Completion Criteria

- [eval:size] Preserve rows before reducing size | bytes <= 500 | lost = 0
"""
DATA = '{"eval":"size","baseline":{"bytes":700,"lost":0},"observed":{"bytes":400,"lost":1}}'


class ThresholdTests(unittest.TestCase):
    def compare(self, spec=SPEC, output=DATA, **overrides):
        receipt = dict(requirement="eval:size", packet="P1", outcome="passed", exit_code=0,
                       sources=[{"path": "SPEC.md"}], source_stability="stable",
                       log={"truncated": False, "complete": True})
        receipt.update(overrides)
        return evaluate(receipt=receipt, packet="P1", validation_relation="matched",
                        active_spec="SPEC.md", spec=spec.encode(), source_match="matched",
                        log_match="matched", retained=output.encode())

    def test_exact_decimal_thresholds_all_operators_and_optional_baseline(self):
        spec = SPEC.replace("bytes <= 500", "rate >= 0.100000001")
        for value, status in (("0.1", "target_missed"), ("0.100000001", "target_met"), ("1", "target_met")):
            result = self.compare(spec, '{"eval":"size","observed":{"rate":' + value + ',"lost":0}}')
            self.assertEqual(result["status"], status)
            self.assertIsNone(result["metrics"][0]["baseline"])
        self.assertEqual(self.compare(output=DATA.replace("400", "501"))["status"], "guard_failed")
        self.assertEqual(self.compare(output=DATA.replace("400", "500").replace('"lost":1', '"lost":0'))["status"],
                         "target_met")

    def test_only_one_visible_row_in_completion_criteria_counts(self):
        row = SPEC.splitlines()[-1]
        hidden = "\n".join(["## Completion Criteria", "````md", "```", row, "````", "~~~", row, "~~~",
                            "<!--", row, "-->", "    " + row, "> " + row, "## History", row, ""])
        self.assertEqual(self.compare("\ufeff" + hidden + SPEC)["status"], "guard_failed")
        self.assertEqual(self.compare(SPEC.replace("\n", "\r\n"))["line"], 3)
        for spec in (hidden, hidden.replace("## History", "## History <!-- archived -->"),
                     SPEC.replace("\n- [eval:", "\u2028- [eval:"),
                     SPEC + SPEC, SPEC + row, SPEC.replace("lost", "bytes"), SPEC.replace("<=", "<"),
                     SPEC.replace(" = 0", " = NaN"), SPEC.replace("size", "size2"), SPEC + "x" * 65536,
                     SPEC.replace("Preserve rows before reducing size", " "), SPEC.replace(" = 0", " = 0 |")):
            with self.subTest(length=len(spec)):
                self.assertEqual(self.compare(spec), {"status": "unverified", "reason": "criterion"})

    def test_history_and_raw_html_examples_cannot_establish_success(self):
        row = SPEC.splitlines()[-1] + "\n"
        success = DATA.replace('"lost":1', '"lost":0')
        for prefix, suffix in (("History\n-------\n", ""), ("Archive\n===\n", ""),
                               ("<pre class=\"sample\">\n", "</pre>"), ("<TEXTAREA>\n", "</TEXTAREA>"),
                               ("<script>\n", "</script>"), ("<style>\n", "</style>")):
            with self.subTest(prefix=prefix):
                spec = "## Completion Criteria\n\n" + prefix + row + suffix
                self.assertEqual(self.compare(spec, success), {"status": "unverified", "reason": "criterion"})
        self.assertEqual(self.compare("<pre>\n" + SPEC + "</pre>\n" + SPEC, success)["status"], "target_met")
        self.assertEqual(self.compare("## Completion Criteria\n\n---\n\n" + row, success)["status"], "target_met")

    def test_malformed_missing_duplicate_or_extra_values_never_pass(self):
        for value in ("NaN", "Infinity", "-Infinity", "null", '"1"', "true", "1e99", "0.0000000001",
                      "1000000000000000", "{}", "[]"):
            with self.subTest(value=value):
                self.assertEqual(self.compare(output=DATA.replace("400", value))["reason"], "measurement")
        for output in (DATA + DATA, DATA + " " * 4096, DATA.replace("size", "other"), DATA.replace("observed", "result"),
                       DATA.replace(',"lost":1', ""), DATA.replace(',"lost":0', ""), DATA.replace("400", '400,"lost":0'),
                       DATA.replace("400", '400,"other":0'), DATA.replace("400", '400,"bytes":400'),
                       "{" + '"eval":"size",' + DATA[1:], "[]", "[" * 1200 + "]" * 1200):
            with self.subTest(length=len(output)):
                self.assertEqual(self.compare(output=output), {"status": "unverified", "reason": "measurement"})

    def test_run_context_precedes_thresholds(self):
        for fields, reason in ((dict(packet="P0"), "packet"), (dict(requirement="size"), "criterion"),
                               (dict(outcome="failed", exit_code=1), "run"), (dict(sources=[]), "spec"),
                               (dict(source_stability="unknown"), "sources"),
                               (dict(log=dict(complete=False, truncated=False)), "log"),
                               (dict(log=dict(complete=True, truncated=True)), "log")):
            with self.subTest(reason=reason):
                self.assertEqual(self.compare(**fields), {"status": "unverified", "reason": reason})


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.state = self.root / "sdad-state.yaml"
        self.state.write_text(STATE.replace("routed_docs: [] # Preserve this note", "routed_docs:\n  - run.json"), encoding="utf-8")
        (self.root / "SPEC.md").write_text(SPEC, encoding="utf-8")
        (self.root / "measure.py").write_text(f"print({DATA!r})", encoding="utf-8")
        self.run_record = collector.collect(
            project=self.root, output="run.json", files=["SPEC.md", "measure.py"],
            argv=[sys.executable, "-I", "-B", "measure.py"], packet="P1",
            requirement="eval:size", scope="example", log_bytes=512)

    def evaluate(self, code):
        before = {p.name: p.read_bytes() for p in self.root.iterdir()}
        run = subprocess.run([sys.executable, "-I", "-X", "utf8", str(SCRIPT),
                              "--project", ".", "--review-evaluation", "run.json"],
                             cwd=self.root, capture_output=True, encoding="utf-8", timeout=15)
        self.assertEqual(run.returncode, code, run.stdout + run.stderr)
        self.assertEqual(run.stderr, "")
        self.assertEqual({p.name: p.read_bytes() for p in self.root.iterdir()}, before)
        self.assertNotIn("argv", run.stdout)
        self.assertEqual(len(run.stdout.splitlines()), 1)
        return json.loads(run.stdout)

    def test_real_exit_zero_cannot_hide_a_lost_row(self):
        review = collector.review_receipt(project=self.root, receipt="run.json")
        self.assertNotIn("evaluation", review)
        report = self.evaluate(1)
        self.assertEqual(report["outcome"], "passed")
        result = report["evaluation"]
        self.assertEqual(result["status"], "guard_failed")
        self.assertEqual(result["line"], 3)
        self.assertEqual(result["principle"], "Preserve rows before reducing size")
        self.assertEqual(result["metrics"], [
            {"name": "bytes", "op": "<=", "target": "500", "baseline": "700", "observed": "400", "met": True},
            {"name": "lost", "op": "=", "target": "0", "baseline": "0", "observed": "1", "met": False}])

    def test_same_packet_changed_spec_cannot_reuse_old_success(self):
        (self.root / "SPEC.md").write_text(SPEC.replace("lost = 0", "lost <= 1"), encoding="utf-8")
        self.assertEqual(self.evaluate(2)["evaluation"], {"status": "unverified", "reason": "sources"})

    def test_only_declared_files_are_read_once_no_command_or_log_text_returned(self):
        (self.root / "run.json.log").write_bytes(b"unrelated secret")
        with patch.object(collector, "_bounded_read", wraps=collector._bounded_read) as read, \
                patch.object(collector.subprocess, "Popen", side_effect=AssertionError("executed")):
            report = collector.review_evaluation(project=self.root, receipt="run.json")
        self.assertEqual(report["evaluation"]["reason"], "log")
        self.assertNotIn("secret", json.dumps(report))
        self.assertCountEqual([c.args[1] for c in read.call_args_list],
                              ["SPEC.md", "measure.py", "run.json.log", "run.json", "run.json",
                               "sdad-state.yaml", "sdad-state.yaml"])

    def test_unregistered_and_mixed_modes_are_refused(self):
        self.state.write_text(STATE, encoding="utf-8")
        for extra in ([], ["--file", "SPEC.md"], ["--", "echo", "no"], ["--review-receipt", "run.json"]):
            run = subprocess.run([sys.executable, "-I", "-B", str(SCRIPT), "--project", ".",
                                  "--review-evaluation", "run.json", *extra], cwd=self.root,
                                 capture_output=True, timeout=15)
            self.assertEqual(run.returncode, 2)
            self.assertEqual(run.stdout, b"")


if __name__ == "__main__":
    unittest.main()
