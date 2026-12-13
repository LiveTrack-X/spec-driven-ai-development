"""Protocol owns the shared, digest-pinned receipt conformance corpus."""
from __future__ import annotations

import importlib.util
import hashlib
import json
from pathlib import Path
import tempfile
import sys
import unittest
from unittest.mock import patch

from test_evidence_receipts import collector

CORPUS = Path(__file__).resolve().parent / "fixtures" / "verification-receipts"
MANIFEST_SHA256 = "852e3277648ee0a93cdb17b6fdd020443b19112450968a98f86455d926ada8d0"
manifest_bytes = (CORPUS / "manifest.json").read_bytes()
assert hashlib.sha256(manifest_bytes).hexdigest() == MANIFEST_SHA256, "Corpus manifest pin changed"
assert hashlib.sha256((CORPUS / "fixture_helper.py").read_bytes()).hexdigest() == json.loads(manifest_bytes)["files"]["fixture_helper.py"], "Fixture helper digest changed"
spec = importlib.util.spec_from_file_location("receipt_corpus_fixture", CORPUS / "fixture_helper.py")
fixture = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixture)


class SharedReceiptConformanceTests(unittest.TestCase):
    def setUp(self):
        self.corpus = fixture.load_corpus(CORPUS, MANIFEST_SHA256)

    def test_review_agrees_with_pinned_reader_observations_without_running_or_writing(self):
        for case in self.corpus["cases"]:
            with self.subTest(case=case["id"]), tempfile.TemporaryDirectory() as directory:
                root = Path(directory).resolve()
                value, path = fixture.materialize(root, self.corpus, case)
                state = root / "sdad-state.yaml"
                if not case.get("registered"):
                    text = state.read_bytes().decode("utf-8")
                    state.write_bytes(fixture.register_text(text, path).encode("utf-8"))
                before = fixture.fingerprint(root)
                with patch.object(collector.subprocess, "Popen", side_effect=AssertionError("Review executed a command")):
                    if case["preview"] == "reject":
                        with self.assertRaises((OSError, ValueError)):
                            collector.review_receipt(project=root, receipt=path)
                    else:
                        result = collector.review_receipt(project=root, receipt=path)
                        self.assertEqual(result["packet_relation"], "current" if value["packet"] == "P1" else "historical")
                        self.assertEqual((result["validation_for"], result["validation_relation"]), ("P1", "matched"))
                        self.assertEqual(result["source_match"], case["reader"])
                        after_run = "unknown" if case["id"] == "source-changed-during" else case["reader"]
                        self.assertEqual(result["files_since_run"], after_run)
                        self.assertEqual(result["log_match"], case.get("log_match", "matched"))
                        for field in ("id", "requirement", "scope", "outcome", "exit_code", "source_stability"):
                            self.assertEqual(result[field], value[field])
                        for field in ("truncated", "complete", "bytes", "total_bytes"):
                            self.assertEqual(result["log"][field], value["log"][field])
                self.assertEqual(fixture.fingerprint(root), before)

    def test_preview_shared_cases_are_bounded_read_only_and_idempotent(self):
        for case in self.corpus["cases"]:
            with self.subTest(case=case["id"]), tempfile.TemporaryDirectory() as directory:
                root = Path(directory).resolve()
                value, receipt = fixture.materialize(root, self.corpus, case)
                before = fixture.fingerprint(root)
                with patch.object(collector.subprocess, "Popen", side_effect=AssertionError("Preview must never execute")):
                    if case["preview"] == "reject":
                        with self.assertRaises((ValueError, OSError)):
                            collector.preview_connection(project=root, receipt=receipt)
                        self.assertEqual(fixture.fingerprint(root), before)
                        continue
                    preview = collector.preview_connection(project=root, receipt=receipt)
                    self.assertEqual(fixture.fingerprint(root), before)
                    self.assertEqual(preview["current_packet"], "P1")
                    self.assertEqual(preview["receipt_packet"], value["packet"])
                    self.assertEqual(preview["receipt_sha256"], fixture.sha256((root / receipt).read_bytes()))
                    fixture.apply_preview(root, preview)
                    registered = fixture.fingerprint(root)
                    again = collector.preview_connection(project=root, receipt=receipt)
                    self.assertEqual(again["registration"], "already_registered")
                    self.assertIsNone(again["suggestion"])
                    self.assertEqual(fixture.fingerprint(root), registered)

    def test_collector_path_policy_agrees_with_actual_preview_metadata_paths(self):
        for case in self.corpus["cases"]:
            if "collector_reject" not in case:
                continue
            with self.subTest(case=case["id"]), tempfile.TemporaryDirectory() as directory:
                root = Path(directory).resolve()
                fixture.materialize(root, self.corpus, case)
                path = case["collector_reject"]
                with self.assertRaises(ValueError):
                    collector.project_path(root, path["path"], directory=path["directory"])
                if case["id"].endswith(("-cwd", "-source", "-receipt")):
                    options = {"project": root, "output": "new-receipt.json", "files": ["source.txt"],
                               "argv": [sys.executable, "-c", "print('must not run')"], "packet": "P1",
                               "requirement": "R1", "scope": "Synthetic rejected path"}
                    if case["id"].endswith("-cwd"):
                        options["cwd"] = path["path"]
                    elif case["id"].endswith("-source"):
                        options["files"] = [path["path"]]
                    else:
                        options["output"] = path["path"]
                    before = fixture.fingerprint(root)
                    with patch.object(collector.subprocess, "Popen", side_effect=AssertionError("Unsafe path launched a command")), self.assertRaises(ValueError):
                        collector.collect(**options)
                    self.assertEqual(fixture.fingerprint(root), before)


if __name__ == "__main__":
    unittest.main()
