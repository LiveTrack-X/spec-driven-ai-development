"""Open-work prose must not waive structural state or release checks."""
from __future__ import annotations

import unittest

import test_long_horizon_review_contracts as fixtures
from sdad_validator.diagnostics import Severity

PACKET_ID = fixtures.PACKET_ID


class CompletionGuidanceTests(unittest.TestCase):
    def test_dependency_prose_preserves_diagnostics_and_actionable_guidance(self):
        fixture = fixtures.LongHorizonReviewContractTests()
        for version in (1, 2):
            for dependency in (
                "Required external hardware verification is unavailable",
                "Separate external follow-up outside current acceptance",
            ):
                for status, severity in (
                    ("software_verified", Severity.WARNING),
                    ("owner_accepted", Severity.ERROR),
                    ("production_ready", Severity.ERROR),
                ):
                    for path, finding_id, document in (
                        ("docs/TODO-Open-Items.md", "packet.open-todo",
                         f"# TODO\n\n## Active Work\n\n- [ ] [packet:{PACKET_ID}] {dependency}\n\n## Release / Production Readiness\n\nNone.\n"),
                        ("review-findings.md", "packet.open-finding",
                         f"# Review Findings\n\n## Active Findings\n\n- [High] [packet:{PACKET_ID}] {dependency}\n\n## Recently Closed\n\nNone.\n"),
                    ):
                        with self.subTest(version=version, status=status, path=path, dependency=dependency):
                            report = fixture.diagnose(version=version, status=status,
                                document_path=path, document=document)
                            matches = [f for f in report.findings if f.id == finding_id]
                            self.assertEqual(len(matches), 1)
                            finding = matches[0]
                            self.assertEqual(finding.severity, severity)
                            self.assertEqual(finding.path, path)
                            self.assertIn("approved SPEC acceptance", finding.remediation)
                            self.assertIn("Keep required external criteria incomplete", finding.remediation)
                            self.assertIn("retain separate follow-ups", finding.remediation)
                            self.assertIn("Do not change status or hide work", finding.remediation)

    def test_legacy_ai_complete_remains_readable_without_automatic_promotion(self):
        report = fixtures.LongHorizonReviewContractTests().diagnose(version=2,
            status="ai_complete", document_path="docs/TODO-Open-Items.md",
            document=f"# TODO\n\n## Active Work\n\n- [ ] [packet:{PACKET_ID}] Pending work\n\n## Release / Production Readiness\n\nNone.\n")
        self.assertNotIn("packet.open-todo", [f.id for f in report.findings])
        self.assertFalse(any(f.id.startswith("state.") and f.severity == Severity.ERROR for f in report.findings))


if __name__ == "__main__":
    unittest.main()
