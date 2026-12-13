from __future__ import annotations

import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from datetime import date
from pathlib import Path
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import sdad
from sdad_validator.diagnostics import DoctorReport, Finding, Severity


def expand(document):
    return dict(document["report"], findings=[
        dict(group["finding"], line=line)
        for group in document["finding_groups"]
        for line in group["lines"]
    ])


class CompactDoctorTests(unittest.TestCase):
    def run_json(self, *args, diagnose=None, encoding="utf-8"):
        data = io.BytesIO()
        errors = io.StringIO()
        with io.TextIOWrapper(data, encoding=encoding, newline="\n", write_through=True) as out:
            code = sdad.run_cli(["doctor", *args], diagnose=diagnose, stdout=out, stderr=errors)
            result = data.getvalue().decode(encoding)
        self.assertEqual(errors.getvalue(), "")
        if "--compact-json" in args and "--json" not in args:
            self.assertEqual(result.count("\n"), 1)
            self.assertTrue(result.endswith("\n"))
            self.assertEqual(json.loads(result)["format"], "sdad.doctor.compact.v1")
        return code, json.loads(result)

    def compare(self, *args, diagnose=None, encoding="utf-8"):
        code, original = self.run_json(*args, "--json", diagnose=diagnose)
        result, compact = self.run_json(*args, "--compact-json", diagnose=diagnose, encoding=encoding)
        self.assertEqual(result, code)
        self.assertEqual(expand(compact), original)
        return result, compact

    def test_groups_only_adjacent_exact_matches_and_keeps_null_and_repeated_lines(self):
        base = Finding("packet.open-todo", Severity.WARNING, "주문 파일", r"docs\작업.md", 9,
                       "근거", "원문 확인")
        items = (base, base, replace(base, line=None), replace(base, line=2),
                 replace(base, evidence="다른 근거"), base, replace(base, path=None),
                 replace(base, message="다른 설명"), replace(base, remediation="별도 조치"),
                 replace(base, severity=Severity.ERROR))
        report = DoctorReport("repo", items, ("state_schema",), ("owner_gates",), 1, 9, 2)
        for encoding in ("utf-8", "ascii"):
            with self.subTest(encoding=encoding):
                diagnose = Mock(return_value=report)
                code, compact = self.compare(str(ROOT), diagnose=diagnose, encoding=encoding)
                self.assertEqual(diagnose.call_count, 2)  # one diagnosis per command
                self.assertEqual(code, 1)
                self.assertEqual([g["lines"] for g in compact["finding_groups"]],
                                 [[9, 9, None, 2]] + [[9]] * 6)

    def test_empty_legacy_and_guarded_reports_keep_their_original_schema(self):
        report = DoctorReport("repo", (), (), ("review_state",), 0, 0, 1)
        for guard, schema in (([], 1), (["--require-version", sdad.DOCTOR_VERSION], 2)):
            with self.subTest(schema=schema):
                code, compact = self.compare(str(ROOT), *guard, diagnose=Mock(return_value=report))
                self.assertEqual(code, 0)
                self.assertEqual(compact["report"]["schema_version"], schema)
                self.assertEqual(compact["finding_groups"], [])

    def test_failure_documents_preserve_exit_code_and_error(self):
        for args in (("--require-version", "0.0.0"), ("--unknown",), (str(ROOT / "no-such-project"),)):
            with self.subTest(args=args):
                code, compact = self.compare(*args)
                self.assertEqual(code, 2)
                self.assertIn("diagnostic_error", compact["report"])
                self.assertEqual(compact["finding_groups"], [])

    def test_conflicting_formats_fail_before_diagnosis(self):
        diagnose = Mock()
        code, doc = self.run_json("--json", "--compact-json", diagnose=diagnose)
        self.assertEqual(code, 2)
        self.assertEqual(doc["diagnostic_error"]["kind"], "invalid_invocation")
        diagnose.assert_not_called()

    def test_real_cli_preserves_all_100_warnings_and_strictness(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "project"
            shutil.copytree(ROOT / "examples/minimal-project", root)
            state = root / "sdad-state.yaml"
            state.write_text(
                state.read_text(encoding="utf-8")
                .replace("YYYY-MM-DD", date.today().isoformat())
                .replace("not_started", "software_verified")
                .replace("Replace with a project check.", "python check.py")
                .replace("Replace with the supported claim.", "Check CSV export."),
                encoding="utf-8",
            )
            (root / "docs/TODO-Open-Items.md").write_text(
                "# TODO\n\n## Active Work\n\n"
                + "".join(f"- [ ] [packet:example] Inspect row {n}.\n" for n in range(100))
                + "\n## Release / Production Readiness\n",
                encoding="utf-8",
            )
            code, normal = self.compare(str(root))
            self.assertEqual(code, 0)
            self.assertEqual(normal["report"]["summary"], {"errors": 0, "warnings": 100})
            self.assertEqual(len(normal["finding_groups"]), 1)
            self.assertEqual(normal["finding_groups"][0]["lines"], list(range(5, 105)))
            cmd = [sys.executable, "-X", "utf8", str(ROOT / "scripts/sdad.py"), "doctor",
                   str(root), "--strict"]
            full, packed = (
                subprocess.run([*cmd, option], capture_output=True, encoding="utf-8", timeout=20)
                for option in ("--json", "--compact-json")
            )
            self.assertEqual((full.returncode, packed.returncode), (1, 1))
            self.assertEqual((full.stderr, packed.stderr), ("", ""))
            self.assertEqual(expand(json.loads(packed.stdout)), json.loads(full.stdout))
            self.assertLess(len(packed.stdout), len(full.stdout))


if __name__ == "__main__":
    unittest.main()
