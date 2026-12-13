from __future__ import annotations

import hashlib
import io
import json
from contextlib import redirect_stderr
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import sdad_context as context

TEMPLATE = ROOT / "templates/project-control-files"
INDEX = "docs/INDEX.md"
STATE = "sdad-state.yaml"


class RouteTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.index = (TEMPLATE / INDEX).read_text(encoding="utf-8")
        self.state = (TEMPLATE / STATE).read_text(encoding="utf-8")
        (self.root / "docs").mkdir()
        self.put(INDEX, self.index)
        self.put(STATE, self.state)
        self.view = context.FilesystemProjectView(self.root)

    def put(self, path, text):
        (self.root / path).write_text(text, encoding="utf-8")

    def cli(self, intent="review", *args, expected=0):
        out = io.StringIO()
        code = context.run_cli(
            ["--root", str(self.root), "route", "--intent", intent, *args], stdout=out,
        )
        text = out.getvalue()
        self.assertEqual(code, expected, text)
        self.assertEqual(text.count("\n"), 1)
        self.assertLessEqual(len(text.encode("utf-8")), context.MAX_ROUTE_BYTES)
        doc = json.loads(text)
        if expected:
            self.assertEqual(set(doc), {"schema_version", "error"})
        return doc

    def test_every_intent_returns_the_actual_row_with_current_source_locations(self):
        intents = "explain review implement correct docs resume protected claim coordination history".split()
        self.assertEqual(set(context.ROUTE_LABELS), set(intents))
        for intent in intents:
            with self.subTest(intent=intent):
                doc = self.cli(intent)
                self.assertEqual(doc["intent"], intent)
                self.assertEqual(doc["row"], self.index.splitlines()[doc["line"] - 1])
                self.assertEqual(doc["row"].split("|")[1].strip(), context.ROUTE_LABELS[intent])
                self.assertEqual(doc["path"], INDEX)
                self.assertEqual(doc["packet"], "bootstrap")
                self.assertEqual(doc["execution_scope"], "packet")
                for key, path in (("sha256", INDEX), ("state_sha256", STATE)):
                    self.assertEqual(doc[key], hashlib.sha256((self.root / path).read_bytes()).hexdigest())

    def test_current_data_is_never_executed_or_followed(self):
        self.put(INDEX, self.index.replace("target, SPEC, active findings", "Inspect local-project.md"))
        self.put(STATE, self.state.replace("owner_gates: []", "owner_gates:\n  - 사용자 승인")
                 .replace("not_started", "deferred").replace("execution_scope: packet", "execution_scope: unit")
                 .replace("Replace with the project validation command.", "PRIVATE_COMMAND")
                 + "\ncurrent_handoff: docs/secret.md\n")
        before = {p: p.read_bytes() if p.is_file() else None for p in self.root.rglob("*")}
        with patch.object(self.view, "read_bytes", wraps=self.view.read_bytes) as reads:
            doc = context.select_route(self.view, "review")
        self.assertEqual({call.args[0] for call in reads.call_args_list}, {STATE, INDEX})
        self.assertIn("Inspect local-project.md", doc["row"])
        self.assertEqual(doc["owner_gates"], ["사용자 승인"])
        self.assertEqual(doc["status"], "deferred")
        self.assertEqual(doc["execution_scope"], "unit")
        self.assertNotIn("secret.md", json.dumps(doc))
        self.assertNotIn("PRIVATE_COMMAND", json.dumps(doc))
        self.assertEqual(self.cli("resume")["current_handoff"], "docs/secret.md")
        self.assertEqual(before, {p: p.read_bytes() if p.is_file() else None for p in self.root.rglob("*")})

    def test_fenced_rows_and_next_sections_are_never_selected(self):
        decoy = "| Review/audit | fake | fake | fake |"
        self.put(INDEX, self.index.replace("## Working Route", "~~~md\n## Working Route\n"
                 + decoy + "\n~~~\n## Working Route\n~~~md\n" + decoy + "\n~~~")
                 .replace("## On-Demand Policy And Playbooks", " # History\n" + decoy))
        self.assertNotIn("fake", self.cli()["row"])

    def test_missing_custom_and_ambiguous_tables_require_direct_review(self):
        row = next(line for line in self.index.splitlines() if line.startswith("| Review/audit |"))
        for text in (
            self.index.replace("## Working Route", "## Something Else"),
            self.index + "\n## Working Route\n",
            self.index.replace("Read now", "Read later"),
            self.index.replace(row + "\n", ""),
            self.index.replace(row, row + "\n" + row),
            self.index.replace(row, "| Review/audit | too few cells |"),
            self.index.replace(row, row.replace("Review/audit", "Review/audit more")),
            (ROOT / "examples/minimal-project" / INDEX).read_text(encoding="utf-8"),
        ):
            self.put(INDEX, text)
            self.assertIn("Working Route", self.cli(expected=2)["error"])

    def test_comments_cannot_supply_hidden_route_instructions(self):
        for opener in ("## Working Route", context.ROUTE_HEADER, "| Review/audit |"):
            self.put(INDEX, self.index.replace(opener, "<!--\n" + opener)
                     .replace("## On-Demand", "-->\n## On-Demand"))
            self.assertIn("Working Route", self.cli(expected=2)["error"])
        self.put(INDEX, self.index.replace("target, SPEC", "<!-- private --> target, SPEC"))
        self.assertIn("Working Route", self.cli(expected=2)["error"])
        self.put(INDEX, "<!-- intro\nnotes -->\n~~~md\n<!--\n~~~\n" +
                 self.index.replace("## Working Route", "## Working Route\n~~~md\n<!--\n~~~") +
                 "\n<!-- footer -->\n")
        self.assertIn("| Review/audit |", self.cli()["row"])

    def test_state_bom_parsing_matches_doctor(self):
        self.put(STATE, "\ufeff" + self.state)
        self.assertEqual(self.cli()["state_sha256"], hashlib.sha256((self.root / STATE).read_bytes()).hexdigest())
        self.put(STATE, "\ufeff\ufeff" + self.state)
        self.assertIn("State v2", self.cli(expected=2)["error"])

    def test_duplicate_revision_guards_do_not_overwrite_a_mismatch(self):
        pins = self.cli()
        for mode, key, flag in (
            (["route", "--intent", "review"], "sha256", "--expect-sha256"),
            (["route", "--intent", "review"], "state_sha256", "--expect-state-sha256"),
            (["read", INDEX], "sha256", "--expect-sha256"),
        ):
            args = ["--root", str(self.root), *mode, flag, "0" * 64, f"{flag}={pins[key]}"]
            out, err = io.StringIO(), io.StringIO()
            with redirect_stderr(err), self.assertRaises(SystemExit) as caught:
                context.run_cli(args, stdout=out)
            self.assertEqual(caught.exception.code, 2)
            self.assertIn(flag, err.getvalue())
            self.assertEqual(out.getvalue(), "")

    def test_state_contract_and_budgets_fail_without_partial_rows_or_gates(self):
        for state in (
            self.state.replace("version: 2", "version: 1"),
            self.state.replace("validation_for: bootstrap", "validation_for: previous"),
            self.state + "\nexecution_scope: packet\n",
            self.state.replace("owner_gates: []", "owner_gates:\n  - " + "가" * 1500),
        ):
            self.put(STATE, state)
            self.cli(expected=2)
        self.put(STATE, self.state)
        for suffix in ("\n" * 501, "가" * 20_000):
            self.put(INDEX, self.index + suffix)
            self.cli(expected=2)

    def test_both_sources_are_revision_pinned_and_rechecked_during_selection(self):
        for path in (STATE, INDEX):
            with self.subTest(path=path):
                result = self.cli()
                pins = ["--expect-sha256", result["sha256"], "--expect-state-sha256", result["state_sha256"]]
                self.assertEqual(self.cli("review", *pins), result)
                original = self.view.read_bytes

                def swap_after_read(target, limit):
                    record = original(target, limit)
                    if path == target:
                        self.put(path, (self.root / path).read_text(encoding="utf-8") + "\n")
                    return record

                with patch.object(self.view, "read_bytes", side_effect=swap_after_read):
                    with self.assertRaisesRegex(context.ContextError, "changed"):
                        context.select_route(self.view, "review")
                self.assertIn("changed", self.cli("review", *pins, expected=2)["error"])

    def test_cli_requires_an_explicit_known_intent(self):
        # The isolated interpreter must find the checkout validator even
        # when the working directory is the separate project under review.
        valid = subprocess.run(
            [sys.executable, "-I", "-X", "utf8", str(ROOT / "scripts/sdad_context.py"),
             "route", "--intent", "review"],
            cwd=self.root, capture_output=True, encoding="utf-8", timeout=15,
        )
        self.assertEqual(valid.returncode, 0, valid.stderr)
        self.assertEqual(json.loads(valid.stdout), self.cli("review"))
        for flags in ([], ["--intent", "auto"], ["--intent", "review", "--intent", "implement"]):
            result = subprocess.run(
                [sys.executable, "-B", "-X", "utf8", str(ROOT / "scripts/sdad_context.py"),
                 "--root", str(self.root), "route", *flags],
                capture_output=True, encoding="utf-8", timeout=15,
            )
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, "")
            self.assertIn("--intent", result.stderr)
