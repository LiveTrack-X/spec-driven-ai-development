from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import sdad
from sdad_instruction_audit import MAX_BYTES, MAX_FINDINGS


class InstructionAuditTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.file = self.root / "AGENTS.md"

    def invoke(self, *args):
        stdout, stderr = io.StringIO(), io.StringIO()
        status = sdad.run_cli(["instruction-audit", *map(str, args)], stdout=stdout, stderr=stderr)
        return status, stdout.getvalue(), stderr.getvalue()

    def test_explicit_file_four_rules_bilingual_utf8_bom_and_read_only(self):
        source = "\n".join([
            "# Instructions", "- Review every step.", "각 단계마다 검토하세요.",
            "You must delegate fact-finding to a specialist.",
            "반드시 서브 에이전트에게 조사를 위임한다.", "**Always** double-check your work.",
            "작업이 끝나면 다시 한번 확인하세요.", "Write out your full chain of thought.",
            "사고 과정을 모두 출력하라.",
        ])
        self.file.write_text(source, encoding="utf-8-sig")
        other = self.root / "CLAUDE.md"
        other.write_text("Always delegate.", encoding="utf-8")
        before = {p: p.read_bytes() for p in self.root.iterdir()}
        code, output, errors = self.invoke(self.file, "--json")
        self.assertEqual((code, errors), (0, ""))
        report = json.loads(output)
        self.assertTrue(report["advisory_only"])
        self.assertEqual(report["path"], self.file.as_posix())
        self.assertEqual(report["finding_count"], 8)
        self.assertEqual([f["line"] for f in report["findings"]], list(range(2, 10)))
        self.assertEqual([f["rule"] for f in report["findings"]], [
            rule for rule in ("per-step-review", "forced-delegation", "vague-recheck", "reasoning-transcript")
            for _ in range(2)])
        self.assertTrue(all(f["reason"] and f["suggestion"] for f in report["findings"]))
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.iterdir()})

    def test_qualified_examples_and_fences_are_not_instructions(self):
        self.file = self.root / "rules.mdc"
        self.file.write_text("\n".join([
            "---", "description: Example", "Review every step.", "---", "# Rules",
            "Review each step when a transaction depends on the previous result.",
            "Always assign an issue number.", "Never delegate every task.", "단계마다 검토하지 마라.",
            "> Review every step.", '"Double-check your work."', "    Always delegate.",
            "~~~~md", "Always delegate.", "~~~", "Always delegate.", "~~~~",
            "## Examples", "Double-check your work.", "### Nested", "Always delegate.",
            "## 작업 지침", "- 매 단계마다 검토하세요.", "반드시 전문가에게 위임해야 할 경우에만 사용한다.",
        ]), encoding="utf-8")
        code, output, _ = self.invoke(self.file, "--json")
        self.assertEqual(code, 0)
        report = json.loads(output)
        self.assertEqual([f["line"] for f in report["findings"]], [23])

    def test_human_output_and_clean_result(self):
        self.file.write_text("Always delegate fact-finding.\n", encoding="utf-8")
        code, output, errors = self.invoke(self.file)
        self.assertEqual((code, errors), (0, ""))
        self.assertIn("advisory only", output)
        self.assertIn("Line 1 [forced-delegation]", output)
        self.assertIn("Suggestion:", output)
        self.file.write_text("Reopen the export and compare its headers with the source.", encoding="utf-8")
        self.assertEqual(json.loads(self.invoke(self.file, "--json")[1])["finding_count"], 0)

    def test_korean_completion_trigger_is_distinct_from_an_exception(self):
        self.file.write_text("작업을 완료하면 다시 확인하세요.\n**검증이 실패하면** 다시 확인하세요.\n",
                             encoding="utf-8")
        code, output, _ = self.invoke(self.file, "--json")
        self.assertEqual(code, 0)
        self.assertEqual([f["line"] for f in json.loads(output)["findings"]], [1])

    def test_only_bounded_local_markdown_is_read(self):
        invalid = self.root / "data.md"
        invalid.write_bytes(b"\xff")
        oversized = self.root / "long.md"
        oversized.write_bytes(b"." * (MAX_BYTES + 1))
        directory = self.root / "folder.md"
        directory.mkdir()
        for path in [directory, invalid, oversized, self.root / "missing.md", self.root / "file.py"]:
            with self.subTest(path=path):
                code, output, errors = self.invoke(path, "--json")
                self.assertEqual((code, errors), (2, ""))
                self.assertIn("error", json.loads(output))
        for path in [self.root / ".env.md", self.root / "credentials.md", self.root / ".git" / "notes.md"]:
            with self.subTest(path=path), patch("sdad_instruction_audit.os.open") as opened:
                code, _, _ = self.invoke(path)
                self.assertEqual(code, 2)
                opened.assert_not_called()

    def test_hardlinked_source_is_rejected_before_open(self):
        self.file.write_text("data", encoding="utf-8")
        link = self.root / "mirror.md"
        try:
            os.link(self.file, link)
        except OSError as exc:
            self.skipTest(f"Hard links unavailable: {exc}")
        with patch("sdad_instruction_audit.os.open") as opened:
            code, output, _ = self.invoke(link, "--json")
            self.assertEqual(code, 2)
            self.assertIn("error", json.loads(output))
            opened.assert_not_called()

    def test_help_invalid_invocation_and_capped_findings(self):
        self.assertIn("instruction-audit", self.invoke("--help")[1])
        self.assertEqual(self.invoke("--help")[0], 0)
        code, doc, errors = self.invoke("--json")
        self.assertEqual((code, errors), (2, ""))
        self.assertIn("error", json.loads(doc))
        self.file.write_text("Always delegate all tasks.\n" * (MAX_FINDINGS + 1), encoding="utf-8")
        code, output, _ = self.invoke("--json", self.file)
        report = json.loads(output)
        self.assertEqual(code, 0)
        self.assertEqual(report["finding_count"], MAX_FINDINGS + 1)
        self.assertEqual(len(report["findings"]), MAX_FINDINGS)
        self.assertTrue(report["truncated"])


if __name__ == "__main__":
    unittest.main()
