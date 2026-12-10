"""Deletion regressions for routing guidance; live behavior is evaluated separately."""
from __future__ import annotations

import contextlib
import io
from pathlib import Path
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import validate_repo as validator


class WorkflowClarityTests(unittest.TestCase):
    def test_current_guidance_contract(self):
        validator.validate_workflow_clarity_contract()

    def test_missing_safety_and_reuse_boundaries_fail(self):
        cases = (
            ("docs/INDEX.md", "Repairs cannot\nbypass gates.", "Repairs may bypass gates."),
            ("docs/INDEX.md", "reuse scoped authorization.", "reuse scoped authorization. Questions permit no writes."),
            ("docs/INDEX.md", "| none | state/evidence/handoff writes", "| affected work | state/evidence/handoff writes"),
            ("docs/INDEX.md", "| scoped work/evidence/state |", "| none |"),
            ("docs/INDEX.md", "| decision/evidence | unauthorized external execution", "| external execution | decision/evidence"),
            ("docs/Repository-Operating-Rules.md", "keep that criterion incomplete", "ignore that criterion"),
            ("docs/Repository-Operating-Rules.md", "Never narrow acceptance", "Narrow acceptance"),
            ("docs/Repository-Operating-Rules.md", "Do not choose `ai_complete`", "Choose `ai_complete`"),
            ("docs/Repository-Operating-Rules.md", "Strict Doctor still fails", "Strict Doctor passes"),
            ("docs/sdad/playbooks/documentation-and-handoff.md", "Do not label a reused result as a new run.", "Label reused results as new runs."),
            ("docs/sdad/playbooks/documentation-and-handoff.md", "dirty work needs", "all work needs"),
            ("docs/sdad/playbooks/evidence-and-risk-gates.md", "do not assume no impact", "assume no impact"),
            ("docs/sdad/playbooks/evidence-and-risk-gates.md", "never waives", "waives"),
        )
        original_read = validator.read
        for suffix, old, new in cases:
            path = "templates/project-control-files/" + suffix
            content = original_read(path)
            self.assertIn(old, content)
            with self.subTest(boundary=old):
                with mock.patch.object(validator, "read", side_effect=lambda p: content.replace(old, new) if p == path else original_read(p)):
                    with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                        validator.validate_workflow_clarity_contract()

    def test_question_examples_may_be_rephrased_without_changing_write_routes(self):
        path = "templates/project-control-files/docs/INDEX.md"
        original_read = validator.read
        changed = original_read(path).replace("Could you fix saving?", "Would you repair the export?")
        changed = changed.replace("Why does saving fail?", "Why did the export fail?")
        changed = changed.replace("reuse scoped authorization.", "reuse scoped authorization. Information questions permit no writes.")
        with mock.patch.object(validator, "read", side_effect=lambda p: changed if p == path else original_read(p)):
            validator.validate_workflow_clarity_contract()

    def test_reporting_omits_ritual_without_omitting_evidence_limits(self):
        content = validator.read("templates/project-control-files/AGENTS.md")
        self.assertIn("omit phase N/A lists", content)
        self.assertIn("never claim evidence from skipped work", content)
        self.assertIn("not in every reply", content)


if __name__ == "__main__":
    unittest.main()
