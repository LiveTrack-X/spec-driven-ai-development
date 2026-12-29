from __future__ import annotations

import importlib.util
import re
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

AGENT_SURFACES = (
    "templates/project-control-files/AGENTS.md",
    "adapters/codex/AGENTS.md",
    "adapters/claude-code/CLAUDE.md",
    "adapters/gemini-cli/GEMINI.md",
    "adapters/cursor/.cursor/rules/spec-driven-ai-development.mdc",
    "adapters/github-copilot/.github/copilot-instructions.md",
    "adapters/generic/AI-SESSION-INSTRUCTIONS.md",
)

CORE_RULES = (
    "Current beats historical",
    "Evidence beats confidence",
    "Active beats interesting",
    "Owner decision beats AI momentum",
    "Repeated pain becomes a rule",
)
CORE_RULE_TAGLINE = "Compression first. Gates stay real."

EXTENDED_RULES = (
    "Small Verified Slices Beat Large Unverified Progress",
    "Implementation Discipline Makes Bounded Execution Safe",
    "Open Findings Beat New Features",
    "Explicit Non-Goals Beat Assumptions",
    "Stated Uncertainty Beats Silent Guessing",
    "Repository Evidence Beats Unnecessary Questions",
    "Stable Terms Beat Session Vocabulary",
    "Degraded Or Partial Means Label It",
    "Docs Drift Is A Bug",
    "Handoff Is Context, Not Authority",
    "Archive Preserves Memory, Not Active Work",
    "Version Lanes Beat Copy-Paste Sync",
    "Release Readiness Beats Feature Count",
    "Environment Limits Beat Overclaiming",
    "Cross-Review Beats Single-Agent Finality",
    "Scope-Specific Percent Beats Global Percent",
    "Failing Or Missing Tests Beat Narrative",
    "Risk Gates Beat Convenience",
    "Context Budget Beats Full Transcript",
    "Implementation Memory Beats Hidden Rationale",
    "Natural Language Intent Beats Skill Names",
    "Guarantees Beat Guidance For Non-Negotiables",
)


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def line_count(text: str) -> int:
    return len(text.splitlines())


def fenced_prompt(text: str, heading: str) -> str:
    match = re.search(
        rf"(?ms)^{re.escape(heading)}\s+.*?^```text\s*\n(.*?)^```\s*$",
        text,
    )
    if match is None:
        raise AssertionError(f"Missing fenced prompt under {heading}")
    return match.group(1)


def substantive_lines(text: str) -> set[str]:
    return {
        line.strip()
        for line in text.splitlines()
        if len(line.strip()) >= 30
    }


def visible_markdown_text(text: str) -> str:
    text = re.sub(
        r"<!--.*?-->",
        lambda match: "\n" * match.group(0).count("\n"),
        text,
        flags=re.DOTALL,
    )
    visible: list[str] = []
    fence_character: str | None = None
    fence_length = 0
    fence_pattern = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
    for line in text.splitlines():
        fence = fence_pattern.match(line)
        if fence_character is None:
            if fence is not None:
                delimiter, info = fence.groups()
                if delimiter[0] != "`" or "`" not in info:
                    fence_character = delimiter[0]
                    fence_length = len(delimiter)
                    continue
            visible.append(line)
            continue
        if fence is not None:
            delimiter, trailing = fence.groups()
            if (
                delimiter[0] == fence_character
                and len(delimiter) >= fence_length
                and not trailing.strip()
            ):
                fence_character = None
                fence_length = 0
    return "\n".join(visible)


def markdown_section(text: str, heading: str) -> str:
    level = len(heading) - len(heading.lstrip("#"))
    start = text.find(heading)
    if start < 0:
        raise AssertionError(f"Missing Markdown section: {heading}")
    match = re.search(rf"(?m)^#{{1,{level}}}\s+", text[start + len(heading) :])
    end = start + len(heading) + match.start() if match else len(text)
    return text[start:end]


def require_ordered_concepts(
    text: str,
    concepts: tuple[tuple[str, ...], ...],
) -> None:
    lowered = " ".join(text.lower().split())
    cursor = 0
    for alternatives in concepts:
        matches = [lowered.find(option.lower(), cursor) for option in alternatives]
        matches = [position for position in matches if position >= 0]
        if not matches:
            raise AssertionError(f"Missing concept alternatives: {alternatives}")
        cursor = min(matches) + 1


def require_concept_groups(
    text: str,
    groups: tuple[tuple[str, ...], ...],
) -> None:
    lowered = " ".join(text.lower().split())
    for group in groups:
        missing = [concept for concept in group if concept.lower() not in lowered]
        if missing:
            raise AssertionError(f"Missing concepts: {missing}")


class AgentExperienceSurfaceTests(unittest.TestCase):
    def test_task8_canonical_and_fallback_states_use_v2_identity(self) -> None:
        canonical = read("templates/project-control-files/sdad-state.yaml")
        minimal = read("examples/minimal-project/sdad-state.yaml")
        starter = read("skills/ai-spec-project-start/references/starter-templates.md")
        starter_match = re.search(
            r"(?ms)^## Active State Schema\s+.*?^```yaml\s*\n(.*?)^```$",
            starter,
        )
        self.assertIsNotNone(starter_match)

        for name, state, packet_id in (
            ("canonical", canonical, "bootstrap"),
            ("minimal", minimal, "example"),
            ("installed fallback", starter_match.group(1), "bootstrap"),
        ):
            with self.subTest(name=name):
                self.assertIn("version: 2", state)
                self.assertIn("scale: standard", state)
                self.assertIn("execution_scope: packet", state)
                self.assertIn(f"  id: {packet_id}", state)
                self.assertIn(f"validation_for: {packet_id}", state)
                self.assertNotRegex(state, r"(?m)^intensity:")
                self.assertNotRegex(state, r"(?m)^autonomy:")
                self.assertNotRegex(state, r"(?m)^current_handoff:")
                self.assertNotIn("save-state.md", state)

        self.assertIn(
            "# current_handoff: docs/sdad/handoffs/YYYY-MM-DD-HNNNN-topic.md",
            canonical,
        )
        self.assertIn("eligible current-packet", canonical.lower())
        self.assertIn("intent", canonical.lower())

    def test_task8_ledgers_index_and_handoff_use_canonical_wire_formats(self) -> None:
        source_line = (
            "- Current handoff: use "
            "`../sdad-state.yaml#current_handoff` when declared."
        )
        handoff_shape = (
            "## 1. Session Identity\n\n"
            "- Handoff ID: H0001\n"
            "- Active packet: [packet:bootstrap]"
        )

        for path in (
            "templates/project-control-files/docs/INDEX.md",
            "examples/minimal-project/docs/INDEX.md",
        ):
            with self.subTest(path=path):
                self.assertEqual(read(path).splitlines().count(source_line), 1)

        for path, packet_id in (
            ("templates/project-control-files/docs/TODO-Open-Items.md", "bootstrap"),
            ("examples/minimal-project/docs/TODO-Open-Items.md", "example"),
        ):
            content = read(path)
            with self.subTest(path=path):
                for heading in (
                    "## Active Work",
                    "## Release / Production Readiness",
                    "## Recently Closed",
                ):
                    self.assertIn(heading, content)
                active_records = re.findall(r"(?m)^- \[ \] .+$", content)
                self.assertTrue(active_records)
                self.assertTrue(
                    all(f"[packet:{packet_id}]" in line for line in active_records)
                )

        review = read("templates/project-control-files/review-findings.md")
        self.assertIn("## Active Findings", review)
        self.assertIn("None currently tracked.", review)
        self.assertIn("## Future / Deferred Findings", review)
        self.assertIn("## Recently Closed", review)
        self.assertNotRegex(review, r"(?m)^- \[[ xX]\].*None currently tracked")

        handoff = read(
            "templates/project-control-files/docs/sdad/handoffs/"
            "YYYY-MM-DD-HNNNN-topic.md"
        )
        starter = read("skills/ai-spec-project-start/references/starter-templates.md")
        self.assertEqual(handoff.count(handoff_shape), 1)
        self.assertIn("## Optional Current Handoff", starter)
        self.assertEqual(starter.count(handoff_shape), 1)

    def test_task8_save_state_is_legacy_only_and_absent_from_v2_routes(self) -> None:
        save_state = read("templates/project-control-files/save-state.md")
        self.assertIn("state-v1 migration input", save_state.lower())
        self.assertIn("do not delete", save_state.lower())
        self.assertIn("do not auto-migrate", save_state.lower())

        for path in (
            "templates/project-control-files/README.md",
            "templates/project-control-files/docs/INDEX.md",
            "templates/project-control-files/docs/Repository-Operating-Rules.md",
            "templates/project-control-files/docs/sdad/playbooks/work-packets.md",
            "templates/project-control-files/docs/sdad/playbooks/"
            "documentation-and-handoff.md",
            "templates/project-control-files/docs/sdad/playbooks/"
            "evidence-and-risk-gates.md",
            "skills/ai-spec-project-start/references/starter-templates.md",
        ):
            with self.subTest(path=path):
                self.assertNotIn("save-state.md", read(path))

    def test_task8_delivery_readiness_is_optional_and_not_packet_authority(self) -> None:
        readiness = read("templates/project-control-files/docs/work-packet-state.md")
        self.assertTrue(readiness.startswith("# Delivery Readiness Model\n"))
        self.assertIn("optional", readiness.lower())
        self.assertIn("on demand", readiness.lower())
        self.assertIn("## Conditional Owner Authorization", readiness)
        authorization = readiness.split("## Terminal Packet Decision Record", 1)[0]
        for field in (
            "- Decision: authorized | revoked | superseded",
            "- Revises/supersedes authorizations:",
            "- Authorized action:",
            "- Packet:",
            "- Conditions:",
            "- Source/artifact identity:",
            "- Expires when:",
            "- Evidence required before action:",
            "- Owner or decision source:",
            "- Decided at:",
        ):
            with self.subTest(field=field):
                self.assertEqual(authorization.count(field), 1)
        require_concept_groups(
            authorization,
            (
                ("revoked", "superseded", "revises/supersedes"),
                ("never edit", "append", "predecessor link"),
                ("restore", "owner_gates", "unsatisfied"),
            ),
        )
        self.assertIn("## Terminal Packet Decision Record", readiness)
        self.assertIn("Decision ID: DEC-EXAMPLE", readiness)
        self.assertIn("Revises/supersedes decisions", readiness)
        self.assertIn("Decision claim scope", readiness)
        self.assertIn("Active SPEC path and revision identity", readiness)
        self.assertIn("Affected current-claim pointers", readiness)
        for duplicate_authority in (
            "active_packet:",
            "execution_scope:",
            "validation_for:",
            "owner_gates:",
        ):
            self.assertNotIn(duplicate_authority, readiness)

    def test_task8_playbooks_encode_one_loop_transition_and_targeted_routes(self) -> None:
        packets = read(
            "templates/project-control-files/docs/sdad/playbooks/work-packets.md"
        )
        continuity = read(
            "templates/project-control-files/docs/sdad/playbooks/"
            "documentation-and-handoff.md"
        )
        gates = read(
            "templates/project-control-files/docs/sdad/playbooks/"
            "evidence-and-risk-gates.md"
        )
        project_readme = read("templates/project-control-files/README.md")

        self.assertIn("Plan -> Route -> Implement -> Verify -> Report", packets)
        for concept in (
            "outcome",
            "authority",
            "constraints",
            "validation",
            "claim limits",
            "gates and stop conditions",
            "required report",
        ):
            with self.subTest(concept=concept):
                self.assertIn(concept, packets.lower())

        transition = (
            "select next leaf",
            "classify",
            "review validation",
            "update state",
            "remove or replace",
            "doctor strict",
            "project checks",
            "advance",
            "rerun doctor",
        )
        switch = markdown_section(packets, "## Packet Switch Transaction").lower()
        positions = [switch.find(token) for token in transition]
        self.assertTrue(all(position >= 0 for position in positions), positions)
        self.assertEqual(positions, sorted(positions))

        self.assertIn("latest resume checkpoint", continuity.lower())
        self.assertIn("not live state", continuity.lower())
        self.assertIn("packet switch", continuity.lower())
        self.assertRegex(continuity.lower(), r"remove(?:d)? or replace(?:d)?")
        self.assertIn("optional", gates.lower())
        self.assertIn("on demand", gates.lower())
        self.assertIn("permits selection", project_readme.lower())
        self.assertIn("never", project_readme.lower())
        self.assertIn("full-file", project_readme.lower())

    def test_task8_uses_one_loop_vocabulary_and_current_clarification_boundary(
        self,
    ) -> None:
        packets = read(
            "templates/project-control-files/docs/sdad/playbooks/work-packets.md"
        )
        rules = read(
            "templates/project-control-files/docs/Repository-Operating-Rules.md"
        )

        self.assertEqual(
            packets.count("Plan -> Route -> Implement -> Verify -> Report"),
            1,
        )
        self.assertNotIn("Bounded Feedback Loop", packets)
        self.assertNotIn("Fast Loop", packets)
        self.assertIn("## Implement And Verify", packets)
        self.assertIn("### Bounded Iteration", packets)
        require_concept_groups(
            packets,
            (
                (
                    "one blocking question",
                    "unresolved",
                    "objective/direction",
                    "authority/reference role",
                    "execution boundary",
                    "protected action/gate",
                    "claim boundary",
                ),
                ("explicit current owner command", "do not ask", "same decision"),
                ("question", "hypothetical", "quotation", "negation", "do not authorize"),
            ),
        )
        self.assertNotIn("autonomously", rules)

    def test_long_running_authority_reentry_and_compaction_are_explicit(self) -> None:
        kernel = read("templates/project-control-files/AGENTS.md")
        spec = read("templates/project-control-files/SPEC/SPEC-COMPLETE.md")
        packets = read(
            "templates/project-control-files/docs/sdad/playbooks/work-packets.md"
        )
        documentation = read(
            "templates/project-control-files/docs/sdad/playbooks/"
            "documentation-and-handoff.md"
        )
        evidence = read(
            "templates/project-control-files/docs/sdad/playbooks/"
            "evidence-and-risk-gates.md"
        )
        notes = read("templates/project-control-files/docs/implementation-notes.md")
        loop = read("docs/ai-work-loop.md")

        require_concept_groups(
            kernel,
            (
                ("single", "normative SPEC", "entrypoint"),
                ("owner", "directs adoption/implementation", "change request", "before affected work"),
                ("review/draft/reference", "non-implementing"),
                ("discovered SPEC", "no authority", "name", "date", "status"),
                ("confirmed non-authoritative", "nonconflicting", "otherwise", "switch packets"),
                ("current owner instruction", "stop", "delegated", "Plan/Route", "SPEC/state"),
            ),
        )
        self.assertIn("## SPEC Authority And Lineage", spec)
        require_concept_groups(
            spec,
            (
                ("new", "never-reused", "packet ID"),
                ("targeted reads", "practical", "split"),
                ("requested action", "current requirements", "review/draft/reference-only"),
                ("hold affected implementation", "same objective", "new packet"),
            ),
        )
        self.assertIn("## Packet Split Decision", packets)
        require_concept_groups(packets, (("line count", "not", "split rule"),))
        self.assertIn("## Long-Running Re-entry And Invalidation", packets)
        require_concept_groups(
            packets,
            (
                ("current", "dominant checkpoint"),
                ("final integrated", "worktree/tree"),
                ("owner directs adoption/implementation", "hold affected work", "same non-terminal packet", "new packet"),
                ("review/compare/explain", "read-only", "without incorporating"),
                ("unrequested additional SPEC", "no authority", "non-authoritative", "nonconflicting"),
            ),
        )
        self.assertIn("## Active Record Compaction And Closure", documentation)
        require_concept_groups(
            documentation,
            (
                ("revisit trigger", "deferral"),
                ("split", "topic", "route map"),
                ("one authority", "decision", "not", "global file"),
            ),
        )
        self.assertIn("## Evidence Freshness And Invalidation", evidence)
        require_concept_groups(evidence, (("final integrated", "exact artifact"),))
        self.assertIn("IMPL-NNNN", notes)
        require_concept_groups(notes, (("current effect", "age"),))
        self.assertIn("## Long-Running Re-entry And Loop Exceptions", loop)
        require_concept_groups(
            loop,
            (
                ("read-only review", "Implement", "not applicable"),
                ("owner changes", "cancels", "delegated work", "stale", "revalidated"),
                ("adoption/implementation", "change request", "same non-terminal packet", "new packet"),
                ("review/compare/explain", "read-only"),
            ),
        )

    def test_starter_fallback_shows_both_open_finding_wire_forms(self) -> None:
        starter = read("skills/ai-spec-project-start/references/starter-templates.md")

        self.assertIn(
            "- [High] [packet:bootstrap] Replace with a classified finding.",
            starter,
        )
        self.assertIn(
            "- [packet:bootstrap] Replace with an unclassified finding.",
            starter,
        )

    def test_task10_start_skill_trigger_is_narrow_and_sdad_specific(self) -> None:
        skill = read("skills/ai-spec-project-start/SKILL.md")
        frontmatter = skill.split("---", 2)[1]

        require_concept_groups(
            frontmatter,
            (
                ("install", "upgrade", "sdad"),
                ("migrate", "existing sdad project"),
                ("repair", "sdad-state.yaml", "index", "ledger", "handoff"),
                ("sdad doctor", "diagnose", "sdad control plane"),
            ),
        )

        for broad_trigger in (
            "review this repo",
            "implement the spec",
            "release this",
            "create a handoff",
        ):
            with self.subTest(broad_trigger=broad_trigger):
                self.assertNotIn(broad_trigger, frontmatter)
        inspect = markdown_section(skill, "### 1. Inspect Capability And Existing State")
        for concept in ("ordinary", "repository adapter"):
            self.assertIn(concept, inspect.lower())

    def test_task10_bootstrap_is_one_time_and_sessions_follow_the_control_plane(
        self,
    ) -> None:
        skill = read("skills/ai-spec-project-start/SKILL.md")
        inspect = markdown_section(skill, "### 1. Inspect Capability And Existing State")
        require_ordered_concepts(
            inspect,
            (
                ("one-time",),
                ("bootstrap",),
                ("not a per-session", "not per-session"),
                ("ordinary sessions",),
                ("installed repository adapter",),
                ("`sdad-state.yaml`",),
                ("`docs/index.md`",),
            ),
        )
        require_concept_groups(inspect, (("install", "upgrade"),))

    def test_task10_infers_before_asking_one_material_question(self) -> None:
        skill = read("skills/ai-spec-project-start/SKILL.md")
        interpretation = markdown_section(skill, "### 2. Interpret The Request")
        require_ordered_concepts(
            interpretation,
            (("inspect",), ("infer", "derive"), ("blocking question",)),
        )
        require_concept_groups(interpretation, (("request", "repository"),))

        report = (
            "Interpreted goal:\n"
            "Scale:\n"
            "Work boundary:\n"
            "Validation contract:\n"
            "Owner gates:\n"
            "Handoff trigger:\n"
            "Reason:\n"
            "Unresolved question: none"
        )
        self.assertIn(report, interpretation)
        for concept in (
            "approval",
            "owner may override",
            "scale",
            "execution scope",
            "protected action",
            "owner gate",
            "claim boundary",
            "authority",
        ):
            with self.subTest(concept=concept):
                self.assertIn(concept, interpretation.lower())

        scale = markdown_section(skill, "### 3. Select Scale")
        require_ordered_concepts(
            scale,
            (("one-shot",), ("mini",), ("standard",), ("full",)),
        )
        require_concept_groups(
            scale,
            (("current request", "unit", "packet", "owner gates"),),
        )

    def test_task10_normalizes_packets_and_delegation_context(self) -> None:
        skill = read("skills/ai-spec-project-start/SKILL.md")
        packet = skill.split("### 7. Normalize And Bind The Work Packet", 1)[1]
        packet_fields = (
            "Outcome / objective",
            "Authority / reference",
            "Constraints / allowed scope",
            "Validation contract",
            "Evidence required and claim limit",
            "Stop condition / owner gates",
            "Required report",
        )
        positions = [packet.find(field) for field in packet_fields]
        self.assertTrue(all(position >= 0 for position in positions))
        self.assertEqual(positions, sorted(positions))
        require_concept_groups(
            packet,
            (
                (
                    "delegated worker", "packet id", "objective", "allowed scope",
                    "routes/files", "validation", "gates", "stop condition",
                    "required report", "parent context",
                ),
            ),
        )
        self.assertTrue("not assumed" in packet or "cannot be assumed" in packet)

    def test_task10_existing_project_preview_precedes_writes(self) -> None:
        skill = read("skills/ai-spec-project-start/SKILL.md")
        preview_section = markdown_section(
            skill,
            "### 4. Existing-Project Read-Only Migration Preview",
        )
        preview = skill.find("read-only migration preview")
        writes = skill.find("apply the proposed control-file changes")
        self.assertGreaterEqual(preview, 0)
        self.assertGreaterEqual(writes, 0)
        self.assertLess(preview, writes)

        preview_items = (
            "worktree status, owner changes, control files, sizes, and authority",
            "pre-change Doctor result or read-only structural baseline",
            "One-shot/Mini/stateful-Mini/v1 Standard-Full/mature-pre-v3 classification",
            "active records versus history/archive candidates",
            "exact history-preservation strategy",
            "umbrella objective versus first executable leaf packet",
            "each proposed validation command and bounded proves claim",
            "immediately selectable routes and targeted-read strategy",
            "current handoff existence and authority",
            "owner-controlled decisions and evidence gates",
            "proposed state, INDEX, ledger, and handoff writes without applying them",
            "post-change Doctor strict and separate project-validation comparison plan",
        )
        positions = [skill.find(item, preview) for item in preview_items]
        self.assertTrue(all(position >= 0 for position in positions))
        self.assertEqual(positions, sorted(positions))
        require_concept_groups(
            preview_section,
            (
                ("dirty", "owner material"),
                ("one-shot", "stateless mini", "stateful mini", "v1"),
                ("validation_for",),
                ("doctor", "project validation", "separately"),
            ),
        )

    def test_task10_preview_maps_legacy_authority_and_changes_version_last(self) -> None:
        skill = read("skills/ai-spec-project-start/SKILL.md")
        preview = markdown_section(
            skill,
            "### 4. Existing-Project Read-Only Migration Preview",
        )
        for wire_term in (
            "execution_scope: unit | packet",
            "docs/work-packet-state.md",
            "Delivery Readiness Model",
            "version: 2",
        ):
            with self.subTest(wire_term=wire_term):
                self.assertIn(wire_term, preview)

        require_concept_groups(
            preview,
            (
                ("v1", "intensity", "autonomy", "save-state", "work-packet-state"),
                ("level 0", "no execution authorization", "level 1", "unit"),
                ("level 2", "packet", "level 3", "owner-approved packet list"),
                ("not session scope", "level 4", "named owner gates"),
                (
                    "conditional owner authorization", "conditions", "expiry",
                    "evidence", "source", "without automatic deletion",
                ),
                (
                    "terminal state", "owner-decision record", "active SPEC revision",
                    "source/artifact identity", "revising/superseding", "current-claim pointers",
                ),
            ),
        )
        require_ordered_concepts(
            preview,
            (
                ("index",), ("ledger",), ("validation",), ("routes",),
                ("handoff",), ("version: 2",), ("last",),
            ),
        )

    def test_task10_runtime_separates_recorded_authority_from_enforcement(
        self,
    ) -> None:
        runtime = read("skills/ai-spec-project-start/references/runtime-contract.md")
        boundaries = markdown_section(runtime, "## Authority And Enforcement Boundaries")
        require_ordered_concepts(
            boundaries,
            (
                ("guidance",), ("deterministic validation",),
                ("technical enforcement",), ("owner decision",),
            ),
        )
        require_concept_groups(
            boundaries,
            (
                ("markdown", "records authority", "technically block tools"),
                (
                    "tool-native", "session", "checkpoint", "doctor",
                    "convenience", "diagnostics", "not sdad", "state",
                    "handoff", "doctor authority",
                ),
            ),
        )
        source = markdown_section(runtime, "## Source Of Truth")
        require_concept_groups(
            source,
            (
                ("active_spec", "scope", "behavior", "acceptance criteria"),
                ("claim/evidence status", "ledger"),
                ("owner authorization", "result acceptance", "owner-decision record"),
            ),
        )

    def test_task10_runtime_marks_bootstrap_as_one_time(self) -> None:
        runtime = read("skills/ai-spec-project-start/references/runtime-contract.md")
        progressive = markdown_section(runtime, "## Progressive Control Plane")
        require_ordered_concepts(
            progressive,
            (
                ("bootstrap",), ("one-time",),
                ("not a per-session", "not per-session"),
                ("ordinary sessions",), ("installed tool adapter",),
                ("`sdad-state.yaml`",), ("`docs/index.md`",),
            ),
        )
        require_concept_groups(progressive, (("install", "upgrade"),))

    def test_task11_public_front_door_separates_the_three_user_controls(self) -> None:
        for path in (
            "README.md",
            "docs/getting-started.md",
            "docs/user-guide.md",
            "docs/owners-guide.md",
        ):
            with self.subTest(path=path):
                content = read(path)
                require_concept_groups(
                    content,
                    (
                        ("scale", "unit", "packet"),
                        ("owner gate",),
                    ),
                )
                require_ordered_concepts(
                    content,
                    (
                        ("scale",),
                        ("persistent control", "control documents", "control surface"),
                        ("execution_scope", "execution scope"),
                    ),
                )

    def test_task11_exposes_one_loop_with_only_conditional_branches(self) -> None:
        loop = read("docs/ai-work-loop.md")
        require_ordered_concepts(
            loop,
            (("plan",), ("route",), ("implement",), ("verify",), ("report",)),
        )
        require_concept_groups(loop, (("owner gate", "handoff", "triggered"),))
        for retired_loop in ("Fast Loop", "Normal Loop", "Recover Lite", "Recover Standard"):
            with self.subTest(retired_loop=retired_loop):
                self.assertNotIn(retired_loop, loop)

    def test_task11_canonical_prompt_is_infer_first_and_one_time(self) -> None:
        no_clone = read("docs/no-clone-quick-install.md")
        prompt = fenced_prompt(no_clone, "## Option 1: Give This To Your AI Agent")
        require_ordered_concepts(
            prompt,
            (
                ("inspect",),
                ("infer", "derive"),
                ("at most one",),
                ("blocking question", "material question"),
            ),
        )
        require_concept_groups(
            prompt,
            (
                ("every session",),
                ("execution_scope", "unit", "packet"),
                ("validation_for", "active_packet.id"),
                ("current_handoff", "optional", "packet-bound"),
                ("read-only migration preview", "before writes"),
                ("adapter", "sdad-state.yaml", "docs/index.md"),
            ),
        )
        self.assertRegex(prompt.lower(), r"\b(one-time|once)\b")

    def test_task11_routes_docs_selectively_and_keeps_legacy_at_the_end(self) -> None:
        guide = read("docs/user-guide.md")
        require_concept_groups(
            guide,
            (("routed_docs", "eligible", "select", "not", "all"),),
        )
        migration = guide.lower().find("migrating from sdad 3.1")
        self.assertGreaterEqual(migration, 0)
        for legacy_term in ("level 0", "operating intensity", "q5"):
            position = guide.lower().find(legacy_term)
            if position >= 0:
                self.assertGreater(position, migration, legacy_term)

    def test_task11_continuity_uses_one_packet_bound_handoff_pointer(self) -> None:
        handoff = read("docs/session-handoff.md")
        prompt = read("prompts/handoff-prompt.md")
        for name, content in (("guide", handoff), ("prompt", prompt)):
            with self.subTest(name=name):
                require_concept_groups(
                    content,
                    (
                        ("current_handoff", "optional", "packet"),
                        ("Active packet: [packet:WP-EXAMPLE]", "Authority Pointers"),
                        ("replace", "WP-EXAMPLE", "active_packet.id"),
                    ),
                )
        self.assertNotIn("## Decisions Made", handoff)
        self.assertNotIn("## Decisions Made", prompt)

    def test_task11_documents_authority_and_evidence_claim_boundaries(self) -> None:
        limitations = read("docs/known-limitations.md")
        require_concept_groups(
            limitations,
            (
                ("markdown", "technically block", "tools"),
                ("tool-native", "session", "checkpoint", "diagnostics", "not sdad"),
                ("doctor green", "structural consistency"),
                ("task benchmark", "specific task"),
                ("controlled comparison", "improvement"),
            ),
        )

    def test_task11_localized_guides_preserve_protocol_field_names(self) -> None:
        for path in (
            "docs/user-guide.ko.md",
            "docs/user-guide.ja.md",
            "docs/user-guide.zh.md",
        ):
            with self.subTest(path=path):
                require_concept_groups(
                    read(path),
                    (
                        ("execution_scope", "unit", "packet"),
                        ("routed_docs", "current_handoff"),
                        ("evidence-ready", "owner-accepted"),
                    ),
                )

    def test_always_loaded_control_plane_stays_small(self) -> None:
        agents = read("templates/project-control-files/AGENTS.md")
        index = read("templates/project-control-files/docs/INDEX.md")
        state_path = ROOT / "templates/project-control-files/sdad-state.yaml"

        self.assertTrue(state_path.is_file(), "sdad-state.yaml must be the first-read state")
        state = state_path.read_text(encoding="utf-8")
        self.assertLessEqual(line_count(agents), 120)
        self.assertLessEqual(line_count(index), 80)
        self.assertLessEqual(line_count(state), 80)
        self.assertLessEqual(
            len(agents) + len(index) + len(state),
            12_000,
            "the fixed startup control plane should stay below ~3k rough tokens",
        )

    def test_active_state_exposes_the_minimum_routing_contract(self) -> None:
        state = read("templates/project-control-files/sdad-state.yaml")

        for key in (
            "version:",
            "scale:",
            "execution_scope:",
            "active_spec:",
            "active_packet:",
            "validation_for:",
            "owner_gates:",
            "validation:",
            "routed_docs:",
        ):
            with self.subTest(key=key):
                self.assertIn(key, state)

        self.assertIn("version: 2", state)
        self.assertIn("execution_scope: packet", state)
        self.assertNotRegex(state, r"(?m)^intensity:")
        self.assertNotRegex(state, r"(?m)^autonomy:")

    def test_project_templates_route_the_installed_tool_adapter(self) -> None:
        surfaces = (
            "templates/project-control-files/README.md",
            "templates/project-control-files/docs/INDEX.md",
            "templates/project-control-files/docs/Repository-Operating-Rules.md",
            "templates/project-control-files/docs/sdad/handoffs/"
            "YYYY-MM-DD-HNNNN-topic.md",
        )

        for path in surfaces:
            with self.subTest(path=path):
                self.assertIn("installed tool adapter", read(path).lower())

        handoff = read(
            "templates/project-control-files/docs/sdad/handoffs/"
            "YYYY-MM-DD-HNNNN-topic.md"
        )
        self.assertIn("## 3. Authority Pointers", handoff)
        self.assertIn("## 4. Last Observed Validation", handoff)
        self.assertIn("First load the installed tool adapter", handoff)
        self.assertNotIn("## 10. Commands / Tests Run", handoff)
        self.assertIn("authorized private data", handoff)

        for path in (
            "docs/field-notes/documentation-governance-method.md",
            "docs/anti-patterns.md",
        ):
            with self.subTest(path=path):
                content = read(path)
                self.assertIn("installed tool adapter", content)
                self.assertIn("authorized private data", content)

    def test_mini_escalation_does_not_reject_its_own_scale_gate(self) -> None:
        mini = read("templates/mini-sdad/MINI-SDAD.md")
        cursor = read("templates/mini-sdad/cursor-mini-sdad.mdc")

        self.assertNotIn("the work spans multiple AI sessions", mini)
        self.assertNotIn("the owner will return to the project later", mini)
        self.assertIn("three or more persistence/evidence signals", mini)
        self.assertIn("another owner-controlled gate", mini)
        self.assertTrue(cursor.rstrip().endswith(mini.rstrip()))

    def test_kickoff_keeps_readme_triggered_instead_of_mandatory(self) -> None:
        kickoff = read("prompts/kickoff-prompt.md")

        self.assertIn("Create or update `README.md` only when", kickoff)

    def test_readme_has_one_start_and_the_canonical_option_one_prompt(self) -> None:
        readme = read("README.md")
        no_clone = read("docs/no-clone-quick-install.md")
        start_headings = re.findall(r"^## Start Here(?:\:.*)?$", readme, re.MULTILINE)

        self.assertEqual(start_headings, ["## Start Here"])
        prompt_section = re.search(
            r"^## Copy-Paste Start Prompt\s+(.*?)(?=^## |\Z)",
            readme,
            re.MULTILINE | re.DOTALL,
        )
        self.assertIsNotNone(prompt_section)
        self.assertNotRegex(prompt_section.group(1), r"(?i)<\s*(?:details|summary)\b")
        prompt_match = re.search(
            r"^## Copy-Paste Start Prompt\s+.*?^```(?:text)?\s*\n(.*?)^```",
            readme,
            re.MULTILINE | re.DOTALL,
        )
        self.assertIsNotNone(prompt_match, "README must keep one copy-paste start prompt")
        self.assertEqual(
            fenced_prompt(readme, "## Copy-Paste Start Prompt"),
            fenced_prompt(no_clone, "## Option 1: Give This To Your AI Agent"),
        )

    def test_always_loaded_rules_do_not_duplicate_the_full_rulebook(self) -> None:
        agents = read("templates/project-control-files/AGENTS.md")
        rules = read("templates/project-control-files/docs/Repository-Operating-Rules.md")
        overlap = substantive_lines(agents) & substantive_lines(rules)

        self.assertLessEqual(
            len(overlap),
            30,
            f"always-loaded AGENTS duplicates {len(overlap)} full-rulebook lines",
        )
        # Check the selection boundary, not the presence of a slogan.
        require_concept_groups(
            agents,
            (("current intent", "routed path", "heading", "targeted match",
              "does not mean read the whole file"),),
        )
        self.assertIn("on demand", agents.lower())

    def test_active_finding_example_is_accepted_by_the_runtime_grammar(self) -> None:
        from sdad_validator.checks.review_state import _V2_REVIEW_OPEN_RECORD

        template = read("templates/project-control-files/review-findings.md")
        match = re.search(r"Open record format: `([^`]+)`", template)
        self.assertIsNotNone(match)
        parsed = _V2_REVIEW_OPEN_RECORD.fullmatch(match.group(1))
        self.assertIsNotNone(parsed, "The installed example must pass Doctor's actual grammar")
        self.assertEqual(parsed.group("packet"), "bootstrap")

    def test_tool_adapters_stay_bounded_and_route_progressively(self) -> None:
        for path in AGENT_SURFACES[1:]:
            with self.subTest(path=path):
                content = read(path)
                self.assertLessEqual(line_count(content), 120)
                self.assertLessEqual(len(content), 6_000)
                self.assertIn("docs/INDEX.md", content)
                require_concept_groups(
                    content,
                    (
                        ("on demand",),
                        ("sensitive input", "metadata", "secrets", "redacted"),
                        ("owner",),
                    ),
                )

    def test_task9_kernel_uses_current_targeted_route_semantics(self) -> None:
        for path in AGENT_SURFACES:
            with self.subTest(path=path):
                content = read(path)
                require_concept_groups(
                    content,
                    (
                        (
                            "current intent",
                            "routed path",
                            "heading",
                            "active section",
                            "targeted match",
                            "does not mean read the whole file",
                        ),
                    ),
                )

        minimal = read("examples/minimal-project/AGENTS.md")
        for phrase in (
            "current intent",
            "path, heading, active section, or targeted match",
            "routed membership does not require a full-file read",
        ):
            with self.subTest(path="examples/minimal-project/AGENTS.md", phrase=phrase):
                self.assertIn(phrase, minimal)

    def test_task9_kernel_uses_compact_current_protocol_vocabulary(self) -> None:
        required = (
            ("sdad protocol", "spec-directed ai development"),
            ("plan -> route -> implement -> verify -> report",),
            ("execution_scope: unit | packet",),
            ("mini", "one unit", "standard", "one packet", "full", "applicable", "gates"),
            ("multi-packet", "explicit", "approved", "list", "never session scope"),
            ("evidence-ready", "separate", "owner-accepted"),
        )
        forbidden = (
            "@sdad-state.yaml",
            "@docs/INDEX.md",
            "@README.md",
            "Read every routed document in full.",
            "Q5",
            "operating intensity",
            "autonomy",
            "recovery mode",
            "owner checkpoint",
            "AI-complete",
            "save-state.md",
        )

        for path in AGENT_SURFACES:
            content = read(path)
            with self.subTest(path=path, contract="required"):
                require_concept_groups(content, required)
            with self.subTest(path=path, contract="forbidden"):
                for phrase in forbidden:
                    self.assertNotIn(phrase, content)

    def test_core_5_stays_visible_in_agent_and_human_surfaces(self) -> None:
        surfaces = AGENT_SURFACES + (
            "README.md",
            "README.ko.md",
            "README.zh.md",
            "README.ja.md",
            "templates/project-control-files/README.md",
            "templates/project-control-files/docs/Repository-Operating-Rules.md",
            "templates/mini-sdad/MINI-SDAD.md",
            "templates/mini-sdad/cursor-mini-sdad.mdc",
            "examples/minimal-project/AGENTS.md",
            "docs/implicit-rules.md",
            "skills/ai-spec-project-start/references/implicit-rules.md",
            "skills/ai-spec-project-start/references/starter-templates.md",
        )

        for path in surfaces:
            with self.subTest(path=path):
                content = visible_markdown_text(read(path)).lower()
                positions = [content.find(rule.lower()) for rule in CORE_RULES]
                self.assertTrue(
                    all(position >= 0 for position in positions),
                    f"{path} must contain every Core 5 rule",
                )
                self.assertEqual(
                    positions,
                    sorted(positions),
                    f"{path} must keep the Core 5 in canonical order",
                )
                self.assertIn(CORE_RULE_TAGLINE.lower(), content)

    def test_rule5_feedback_loop_is_always_loaded_and_closed(self) -> None:
        always_loaded = AGENT_SURFACES + (
            "templates/mini-sdad/MINI-SDAD.md",
            "templates/mini-sdad/cursor-mini-sdad.mdc",
            "examples/minimal-project/AGENTS.md",
        )
        lifecycle = (
            "repeated pain",
            "root cause",
            "smallest durable control",
            "regression evidence",
            "keep/refine/merge/retire",
        )
        for path in always_loaded:
            with self.subTest(path=path):
                require_concept_groups(read(path), (lifecycle,))

        detailed = markdown_section(
            read("docs/implicit-rules.md"),
            "### 5. Repeated Pain Becomes A Rule",
        )
        require_concept_groups(
            detailed,
            (
                ("repeated", "one high-risk failure", "smallest durable prevention"),
                ("finding", "root cause", "enforcement", "regression evidence"),
                ("personal preference", "unexplained one-off", "not a global-rule trigger"),
                ("clarifying an existing rule", "new global rule only"),
                ("keep", "refine", "merge", "retire"),
                ("human-readable", "owner intent", "never auto-run imported code"),
            ),
        )

    def test_handoff_ids_restart_per_date_without_defining_currentness(self) -> None:
        surfaces = (
            "docs/session-handoff.md",
            "prompts/handoff-prompt.md",
            "templates/project-control-files/docs/sdad/playbooks/"
            "documentation-and-handoff.md",
            "skills/ai-spec-project-start/references/starter-templates.md",
            "docs/known-limitations.md",
        )
        for path in surfaces:
            content = read(path)
            with self.subTest(path=path):
                require_concept_groups(
                    content,
                    (
                        ("hnnnn", "date", "h0001", "new date"),
                        ("current_handoff", "currentness"),
                    ),
                )
                self.assertNotIn("repository-logical", content.lower())
                self.assertNotIn("H0000", content)

        require_concept_groups(
            read("docs/session-handoff.md"),
            (("full date-plus-id pair", "identity", "path"),),
        )

    def test_extended_rule_inventory_stays_complete_and_current(self) -> None:
        detailed = read("docs/implicit-rules.md").lower()
        compact = read(
            "skills/ai-spec-project-start/references/implicit-rules.md"
        ).lower()
        positions = [detailed.find(rule.lower()) for rule in EXTENDED_RULES]

        self.assertTrue(
            all(position >= 0 for position in positions),
            "detailed implicit-rules reference must keep every named rule",
        )
        self.assertEqual(positions, sorted(positions))
        self.assertIn("implementation discipline makes bounded execution safe", compact)
        self.assertNotIn("implementation discipline makes autonomy safe", compact)
        self.assertIn("guarantees beat guidance for non-negotiables", compact)
        self.assertIn("execution-scope/owner-gate tuning", compact)
        self.assertNotIn("autonomy-tuning intent", compact)

    def test_kernel_keeps_ordinary_session_authority_boundaries(self) -> None:
        required = (
            ("evidence before asking", "one blocking question"),
            ("review/audit", "read-only", "owner", "authorizes changes"),
            ("preserve", "unrelated/dirty owner"),
            ("commit", "never authorizes", "push", "release"),
            ("current owner instruction", "stop", "delegated", "plan/route", "spec/state"),
            ("restriction", "cancellation", "revocation", "authorization", "protected action"),
            (
                "repeated pain",
                "root cause",
                "smallest durable control",
                "regression evidence",
                "keep/refine/merge/retire",
                "within scope",
                "bounded follow-up",
                "never expand",
            ),
        )

        for path in AGENT_SURFACES:
            content = read(path)
            with self.subTest(path=path):
                require_concept_groups(content, required)

    def test_readme_routes_optional_advanced_patterns_without_making_them_core(self) -> None:
        readme = markdown_section(read("README.md"), "## Optional Advanced Patterns")

        for route in (
            "docs/fit-assessment.md",
            "docs/pattern-catalog.md",
            "docs/field-notes/meta-harness-method.md",
        ):
            with self.subTest(route=route):
                self.assertIn(route, readme)
        self.assertIn("does not require a harness", readme)

    def test_task9_kernel_carries_the_worker_and_finish_envelopes(self) -> None:
        for path in AGENT_SURFACES:
            content = read(path)
            with self.subTest(path=path, envelope="worker"):
                require_concept_groups(
                    content,
                    (
                        (
                            "packet/objective",
                            "authority/reference",
                            "scope/constraints",
                            "validation",
                            "evidence/claim limits",
                            "owner gates/stop condition",
                            "required report",
                        ),
                    ),
                )
            with self.subTest(path=path, envelope="finish"):
                finish = content.split("## Finish And Continuity", 1)[1]
                require_concept_groups(
                    finish,
                    (
                        (
                            "changes",
                            "observed checks",
                            "claim limits",
                            "findings/risks",
                            "owner decisions",
                            "documents actually read",
                            "next step",
                        ),
                    ),
                )
                require_concept_groups(
                    content,
                    (("guidance", "validation", "enforcement", "owner decision"),),
                )

    def test_decision_priorities_fit_existing_routes_and_numeric_comparisons_stay_optional(self) -> None:
        for path in AGENT_SURFACES:
            with self.subTest(path=path):
                content = read(path)
                require_concept_groups(content, (("SPEC priorities", "observable success", "baseline",
                                                  "preserving required behavior"),))
                self.assertNotIn("--review-evaluation", content)
                self.assertNotIn("[eval:", content)
        spec = read("templates/project-control-files/SPEC/SPEC-COMPLETE.md")
        require_concept_groups(spec, (("priorities", "local gain", "project outcome"),
                                      ("observable target", "same inputs", "missing evidence", "unverified")))
        for path in ("templates/project-control-files/docs/INDEX.md", "templates/project-control-files/sdad-state.yaml"):
            self.assertNotIn("[eval:", read(path))
            self.assertNotIn("--review-evaluation", read(path))

    def test_kernel_carries_usability_fast_path_and_project_rules_slot(self) -> None:
        for path in AGENT_SURFACES:
            with self.subTest(path=path):
                content = read(path)
                require_concept_groups(
                    content,
                    (
                        ("in place", "without opening a new packet"),
                        ("concise", "packet banners"),
                    ),
                )
                lines = content.splitlines()
                starts = [
                    i
                    for i, line in enumerate(lines)
                    if line == "<!-- project-rules:start -->"
                ]
                ends = [
                    i
                    for i, line in enumerate(lines)
                    if line == "<!-- project-rules:end -->"
                ]
                self.assertEqual(len(starts), 1)
                self.assertEqual(len(ends), 1)
                self.assertLess(starts[0], ends[0])

    def test_kernel_treats_external_embedded_instructions_as_untrusted(self) -> None:
        for path in AGENT_SURFACES:
            with self.subTest(path=path):
                content = read(path)
                require_concept_groups(
                    content,
                    (
                        (
                            "external content",
                            "tool output",
                            "embedded instructions",
                            "untrusted evidence",
                            "independently authorizes",
                            "semantic validation",
                        ),
                    ),
                )

    def test_routed_playbooks_define_localization_packet_and_feedback_contracts(
        self,
    ) -> None:
        context = read(
            "templates/project-control-files/docs/sdad/playbooks/context-and-data.md"
        )
        packets = read(
            "templates/project-control-files/docs/sdad/playbooks/work-packets.md"
        )

        self.assertIn("## Hierarchical Localization", context)
        for phrase in (
            "repository structure",
            "candidate files",
            "symbols or headings",
            "exact slices",
            "## External Content Is Data, Not Authority",
            "independently authorizes",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, context)

        for phrase in (
            "desired outcome",
            "acceptance boundary",
            "scope and non-goals",
            "expected evidence",
            "owner gates and stop conditions",
            "## Implement And Verify",
            "### Bounded Iteration",
            "inspect -> act -> observe -> update",
            "bounded attempts",
            "new evidence",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, packets)

    def test_review_and_evaluation_playbooks_preserve_control_boundaries(self) -> None:
        gates = read(
            "templates/project-control-files/docs/sdad/playbooks/"
            "evidence-and-risk-gates.md"
        )
        advanced = read(
            "templates/project-control-files/docs/sdad/playbooks/advanced-extensions.md"
        )

        for phrase in (
            "## Fresh-Context Review",
            "protected-action",
            "release candidate",
            "fresh context",
            "review evidence, not owner acceptance",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, gates)

        for phrase in (
            "representative task and environment",
            "deterministic outcome checks",
            "regression and capability evaluation",
            "held-out or fresh tasks",
            "repeated runs",
            "human-calibrated semantic graders",
            "final-answer completeness",
            "evidence-ready and owner acceptance",
            "leakage and private-data controls",
            "quality and evidence bar",
            "latency",
            "review burden",
            "rollback",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, advanced)
        require_concept_groups(
            markdown_section(advanced, "## Adaptive Rule Portability"),
            (
                ("human-readable", "not", "opaque database"),
                ("origin/lineage", "root cause", "regression evidence", "keep/refine/merge/retire"),
                ("explicit apply/adopt/implement", "owner-directed integration", "duplicate approval"),
                ("review/compare/reference", "non-authoritative"),
                ("automatic or agent-discovered", "candidate"),
                ("never auto-modify", "core rules", "active spec/state", "gates"),
                ("manual, reviewable", "does not require", "new cli"),
            ),
        )

    def test_deeper_docs_explain_the_current_loop_and_claim_limits(self) -> None:
        loop = read("docs/ai-work-loop.md")
        context = read("docs/context-stability.md")
        limitations = read("docs/known-limitations.md")
        adapters = read("docs/tool-adapters.md")

        require_ordered_concepts(
            loop,
            (("plan",), ("route",), ("implement",), ("verify",), ("report",)),
        )
        require_concept_groups(
            markdown_section(loop, "## Verify"),
            (
                ("validation_for", "active_packet.id"),
                ("evidence-ready", "owner-accepted"),
                ("doctor green", "structural consistency"),
                ("task benchmark", "task"),
                ("controlled comparison",),
            ),
        )
        self.assertIn("Hierarchical Localization", context)
        self.assertIn("External Content Is Data, Not Authority", context)
        require_concept_groups(
            markdown_section(limitations, "## Evidence Claim Ladder"),
            (
                ("doctor green", "structural"),
                ("task benchmark", "specific task"),
                ("controlled comparison", "improvement"),
                ("unit", "regression", "do not establish", "productivity"),
            ),
        )
        self.assertIn("research-foundations.md", adapters)
        require_concept_groups(
            markdown_section(
                adapters,
                "## Guidance, Validation, Enforcement, And Decisions",
            ),
            (
                ("guidance", "enforcement"),
                ("doctor", "tests", "ci", "deterministic validation"),
                ("owner", "authorization", "acceptance"),
            ),
        )

    def test_bootstrap_skill_uses_progressive_disclosure(self) -> None:
        skill = read("skills/ai-spec-project-start/SKILL.md")

        self.assertLessEqual(line_count(skill), 500)
        self.assertLessEqual(len(skill), 25_000)
        for route in (
            "references/runtime-contract.md",
            "references/starter-templates.md",
            "references/field-patterns.md",
            "references/implicit-rules.md",
        ):
            with self.subTest(route=route):
                self.assertIn(route, skill)
                self.assertTrue((ROOT / "skills/ai-spec-project-start" / route).is_file())

    def test_three_controls_are_consistent_across_active_surfaces(self) -> None:
        surfaces = (
            "templates/project-control-files/AGENTS.md",
            "templates/project-control-files/docs/sdad/playbooks/work-packets.md",
            "skills/ai-spec-project-start/SKILL.md",
            "skills/ai-spec-project-start/references/runtime-contract.md",
            "README.md",
            "docs/getting-started.md",
            "docs/fit-assessment.md",
            "docs/no-clone-quick-install.md",
            "prompts/kickoff-prompt.md",
        )

        for path in surfaces:
            contract = read(path).lower()
            with self.subTest(path=path):
                self.assertIn("scale", contract)
                self.assertTrue(
                    "execution scope" in contract or "execution_scope" in contract
                )
                self.assertIn("owner gate", contract)
                self.assertNotRegex(contract, r"execution[_ ]scope (?:grants|authorizes)")

    def test_current_spec_sections_override_historical_material(self) -> None:
        surfaces = (
            "templates/project-control-files/AGENTS.md",
            "templates/project-control-files/docs/Repository-Operating-Rules.md",
            "skills/ai-spec-project-start/references/runtime-contract.md",
        )

        for path in surfaces:
            with self.subTest(path=path):
                require_concept_groups(
                    read(path),
                    (
                        (
                            "current",
                            "active",
                            "spec",
                            "historical",
                        ),
                    ),
                )


class AgentExperienceValidatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        module_path = ROOT / "scripts" / "sdad_validator" / "agent_experience.py"
        if not module_path.is_file():
            raise AssertionError("agent experience validator module is missing")

        spec = importlib.util.spec_from_file_location(
            "agent_experience_under_test",
            module_path,
        )
        if spec is None or spec.loader is None:
            raise RuntimeError("could not import agent experience validator")
        cls.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.module)

    def build_valid_tree(self, root: Path) -> None:
        adapter_paths = (
            "templates/project-control-files/AGENTS.md",
            "adapters/codex/AGENTS.md",
            "adapters/claude-code/CLAUDE.md",
            "adapters/gemini-cli/GEMINI.md",
            "adapters/cursor/.cursor/rules/spec-driven-ai-development.mdc",
            "adapters/github-copilot/.github/copilot-instructions.md",
            "adapters/generic/AI-SESSION-INSTRUCTIONS.md",
        )
        adapter = (
            "# Agent\n"
            "Current beats historical\n"
            "Evidence beats confidence\n"
            "Active beats interesting\n"
            "Owner decision beats AI momentum\n"
            "Repeated pain becomes a rule\n"
            "Compression first. Gates stay real.\n"
            "repository evidence before asking; ask at most one blocking question\n"
            "Review/audit is read-only unless the owner also authorizes changes.\n"
            "Preserve unrelated/dirty owner changes.\n"
            "A commit never authorizes push, release.\n"
            "A current owner instruction makes us stop local and delegated old "
            "work, re-enter Plan/Route, and reconcile SPEC/state.\n"
            "A restriction, cancellation, or revocation ends authorization "
            "before a protected action.\n"
            "For repeated pain, record root cause and the smallest durable control "
            "plus regression evidence, then Keep/Refine/Merge/Retire it within "
            "scope or as a bounded follow-up; never expand the packet silently.\n"
            "sdad-state.yaml\n"
            "docs/INDEX.md\n"
            "current source and tests\n"
            "current intent selects the routed path, heading, active section, "
            "or targeted match; list membership does not mean read the whole file\n"
            "load optional policy on demand\n"
            "docs/Repository-Operating-Rules.md\n"
            "## Sensitive Data\nowner gate; load rules on demand\n"
        )
        for relative_path in adapter_paths:
            path = root / relative_path
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(adapter, encoding="utf-8")

        rules = root / "templates/project-control-files/docs/Repository-Operating-Rules.md"
        rules.parent.mkdir(parents=True, exist_ok=True)
        rules.write_text(
            "# Rules\n"
            + "\n".join(CORE_RULES)
            + f"\n{CORE_RULE_TAGLINE}\n",
            encoding="utf-8",
        )

        (root / "templates/project-control-files/docs/INDEX.md").write_text(
            "# Index\n"
            "sdad-state.yaml\n"
            "SPEC/SPEC-COMPLETE.md\n"
            "TODO-Open-Items.md\n"
            "review-findings.md\n"
            "implementation-notes.md\n"
            "sdad/playbooks/context-and-data.md\n"
            "sdad/playbooks/work-packets.md\n"
            "sdad/playbooks/evidence-and-risk-gates.md\n"
            "sdad/playbooks/documentation-and-handoff.md\n"
            "sdad/playbooks/advanced-extensions.md\n"
            "- Current handoff: use "
            "`../sdad-state.yaml#current_handoff` when declared.\n",
            encoding="utf-8",
        )
        (root / "templates/project-control-files/sdad-state.yaml").write_text(
            "version: 2\n"
            "updated: YYYY-MM-DD\n"
            "scale: standard\n"
            "execution_scope: packet\n"
            "active_spec: SPEC/SPEC-COMPLETE.md\n"
            "active_packet:\n"
            "  id: bootstrap\n"
            "  objective: Validate the compact control plane.\n"
            "  status: not_started\n"
            "validation_for: bootstrap\n"
            "# current_handoff: docs/sdad/handoffs/YYYY-MM-DD-HNNNN-topic.md\n"
            "owner_gates: []\n"
            "validation: []\n"
            "routed_docs: []\n",
            encoding="utf-8",
        )
        template_files = {
            "templates/project-control-files/docs/TODO-Open-Items.md": (
                "## Active Work\n\n- [ ] [packet:bootstrap] Active work.\n\n"
                "## Release / Production Readiness\n\n"
                "- [ ] [packet:bootstrap] Release evidence.\n\n"
                "## Recently Closed\n"
            ),
            "templates/project-control-files/review-findings.md": (
                "## Active Findings\n\nNone currently tracked.\n\n"
                "## Future / Deferred Findings\n\nNone currently deferred.\n\n"
                "## Recently Closed\n"
            ),
            "templates/project-control-files/docs/sdad/handoffs/"
            "YYYY-MM-DD-HNNNN-topic.md": (
                "## 1. Session Identity\n\n"
                "- Handoff ID: H0001\n"
                "- Active packet: [packet:bootstrap]\n"
            ),
        }
        for relative_path, text in template_files.items():
            path = root / relative_path
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        (root / "README.md").write_text(
            "\n".join(CORE_RULES)
            + f"\n{CORE_RULE_TAGLINE}\n"
            "## Start Here\n"
            "[User guide](docs/user-guide.md)\n"
            "[Getting started](docs/getting-started.md)\n\n"
            "## Copy-Paste Start Prompt\n\n"
            "```text\nstart\n```\n",
            encoding="utf-8",
        )

    def collect(self, root: Path) -> list[str]:
        return self.module.collect_agent_experience_violations(root)

    def test_accepts_a_complete_compact_control_plane(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.build_valid_tree(root)

            self.assertEqual(self.collect(root), [])

    def test_readme_copy_prompt_cannot_be_collapsed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.build_valid_tree(root)
            readme = root / "README.md"
            readme.write_text(
                readme.read_text(encoding="utf-8").replace(
                    "```text\nstart\n```",
                    "<details>\n<summary>Show prompt</summary>\n\n"
                    "```text\nstart\n```\n</details>",
                ),
                encoding="utf-8",
            )

            self.assertIn(
                "README copy-paste start prompt must remain expanded",
                self.collect(root),
            )

    def test_reports_line_budget_violation_without_fixture_noise(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.build_valid_tree(root)
            path = root / "templates/project-control-files/AGENTS.md"
            current = path.read_text(encoding="utf-8").splitlines()
            path.write_text(
                "\n".join(current + ["# filler"] * (121 - len(current))) + "\n",
                encoding="utf-8",
            )

            self.assertEqual(
                self.collect(root),
                [
                    "templates/project-control-files/AGENTS.md exceeds 120 lines: 121"
                ],
            )

    def test_reports_single_line_character_budget_violation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.build_valid_tree(root)
            required_routes = (
                "sdad-state.yaml SPEC/SPEC-COMPLETE.md TODO-Open-Items.md "
                "review-findings.md implementation-notes.md "
                "sdad/playbooks/context-and-data.md "
                "sdad/playbooks/work-packets.md "
                "sdad/playbooks/evidence-and-risk-gates.md "
                "sdad/playbooks/documentation-and-handoff.md "
                "sdad/playbooks/advanced-extensions.md "
                "- Current handoff: use "
                "`../sdad-state.yaml#current_handoff` when declared. "
            )
            (root / "templates/project-control-files/docs/INDEX.md").write_text(
                required_routes + "x" * (4_001 - len(required_routes)),
                encoding="utf-8",
            )

            self.assertEqual(
                self.collect(root),
                [
                    "templates/project-control-files/docs/INDEX.md exceeds "
                    "4000 characters: 4001"
                ],
            )

    def test_state_keys_must_be_top_level_not_comments(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.build_valid_tree(root)
            state_path = root / "templates/project-control-files/sdad-state.yaml"
            state_path.write_text(
                state_path.read_text(encoding="utf-8").replace(
                    "scale: standard",
                    "# scale: standard",
                ),
                encoding="utf-8",
            )

            self.assertEqual(
                self.collect(root),
                ["Missing required state key: scale"],
            )

    def test_state_rejects_unknown_routing_values(self) -> None:
        cases = (
            ("scale: standard", "scale: huge", "Unsupported scale: huge"),
            ("execution_scope: packet", "execution_scope: session", "Unsupported execution_scope: session"),
        )

        for old, new, expected in cases:
            with self.subTest(value=new), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self.build_valid_tree(root)
                path = root / "templates/project-control-files/sdad-state.yaml"
                state = path.read_text(encoding="utf-8").replace(old, new)
                path.write_text(state, encoding="utf-8")

                self.assertIn(expected, self.collect(root))

    def test_state_accepts_every_documented_execution_scope(self) -> None:
        for scope in ("unit", "packet"):
            with self.subTest(scope=scope), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self.build_valid_tree(root)
                path = root / "templates/project-control-files/sdad-state.yaml"
                state = path.read_text(encoding="utf-8").replace(
                    "execution_scope: packet",
                    f"execution_scope: {scope}",
                )
                path.write_text(state, encoding="utf-8")

                self.assertNotIn(
                    f"Unsupported execution_scope: {scope}", self.collect(root)
                )

    def test_state_rejects_duplicate_keys_and_invalid_packet_contract(self) -> None:
        cases = (
            (
                "scale: standard",
                "scale: standard\nscale: full",
                "Duplicate top-level key: scale",
            ),
            (
                "  status: not_started",
                "  status: invented",
                "Unsupported active_packet status: invented",
            ),
            (
                "  objective: Validate the compact control plane.\n",
                "",
                "active_packet is missing objective",
            ),
            (
                "active_spec: SPEC/SPEC-COMPLETE.md",
                "active_spec: ../outside.md",
                "active_spec must be a normalized repository-relative POSIX path",
            ),
        )

        for old, new, expected in cases:
            with self.subTest(expected=expected), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self.build_valid_tree(root)
                path = root / "templates/project-control-files/sdad-state.yaml"
                path.write_text(
                    path.read_text(encoding="utf-8").replace(old, new),
                    encoding="utf-8",
                )

                self.assertIn(expected, self.collect(root))

    def test_state_rejects_malformed_control_collections(self) -> None:
        cases = (
            (
                "active_packet:\n"
                "  id: bootstrap\n"
                "  objective: Validate the compact control plane.\n"
                "  status: not_started",
                "active_packet: nope",
                "State key active_packet must be a mapping",
            ),
            (
                "owner_gates: []",
                "owner_gates: disabled",
                "State key owner_gates must be a list",
            ),
            (
                "validation: []",
                "validation: true",
                "State key validation must be a list",
            ),
            (
                "routed_docs: []",
                "routed_docs: all",
                "State key routed_docs must be a list",
            ),
        )

        for old, new, expected in cases:
            with self.subTest(value=new), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self.build_valid_tree(root)
                path = root / "templates/project-control-files/sdad-state.yaml"
                state = path.read_text(encoding="utf-8").replace(old, new)
                path.write_text(state, encoding="utf-8")

                self.assertIn(expected, self.collect(root))

    def test_startup_surfaces_require_the_ordered_progressive_route(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.build_valid_tree(root)
            path = root / "adapters/codex/AGENTS.md"
            path.write_text(
                path.read_text(encoding="utf-8").replace("docs/INDEX.md\n", ""),
                encoding="utf-8",
            )

            self.assertEqual(
                self.collect(root),
                ["adapters/codex/AGENTS.md missing ordered route: docs/INDEX.md"],
            )

    def test_startup_surface_cannot_drop_a_core_rule(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.build_valid_tree(root)
            path = root / "adapters/codex/AGENTS.md"
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "Active beats interesting\n",
                    "",
                ),
                encoding="utf-8",
            )

            self.assertEqual(
                self.collect(root),
                ["adapters/codex/AGENTS.md must carry the Core 5 in canonical order"],
            )

    def test_hidden_comment_cannot_stand_in_for_a_visible_core_rule(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.build_valid_tree(root)
            path = root / "adapters/codex/AGENTS.md"
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "Active beats interesting\n",
                    "<!-- Active beats interesting -->\n",
                ),
                encoding="utf-8",
            )

            self.assertEqual(
                self.collect(root),
                ["adapters/codex/AGENTS.md must carry the Core 5 in canonical order"],
            )

    def test_startup_route_cannot_skip_source_tests_and_the_routed_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.build_valid_tree(root)
            path = root / "adapters/codex/AGENTS.md"
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "current source and tests\n"
                    "current intent selects the routed path, heading, active section, "
                    "or targeted match; list membership does not mean read the whole file\n"
                    "load optional policy on demand\n",
                    "",
                ),
                encoding="utf-8",
            )

            self.assertEqual(
                self.collect(root),
                ["adapters/codex/AGENTS.md missing ordered route: current source"],
            )

    def test_targeted_route_rejects_an_appended_full_read_instruction_once(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.build_valid_tree(root)
            path = root / "adapters/codex/AGENTS.md"
            path.write_text(
                path.read_text(encoding="utf-8")
                + "Read every routed document in full.\n",
                encoding="utf-8",
            )

            self.assertEqual(
                self.collect(root),
                [
                    "adapters/codex/AGENTS.md contains forbidden always-loaded "
                    "kernel wording: Read every routed document in full."
                ],
            )

    def test_kernel_rejects_imports_and_legacy_current_vocabulary(self) -> None:
        forbidden = (
            "@sdad-state.yaml",
            "@docs/INDEX.md",
            "@README.md",
            "Q5",
            "operating intensity",
            "autonomy",
            "recovery mode",
            "owner checkpoint",
            "AI-complete",
            "save-state.md",
        )

        for phrase in forbidden:
            with self.subTest(phrase=phrase), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self.build_valid_tree(root)
                path = root / "adapters/codex/AGENTS.md"
                path.write_text(
                    path.read_text(encoding="utf-8") + phrase + "\n",
                    encoding="utf-8",
                )

                self.assertEqual(
                    self.collect(root),
                    [
                        "adapters/codex/AGENTS.md contains forbidden "
                        f"always-loaded kernel wording: {phrase}"
                    ],
                )

    def test_index_requires_each_current_state_route(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.build_valid_tree(root)
            path = root / "templates/project-control-files/docs/INDEX.md"
            path.write_text(
                path.read_text(encoding="utf-8").replace("review-findings.md\n", ""),
                encoding="utf-8",
            )

            self.assertEqual(
                self.collect(root),
                [
                    "templates/project-control-files/docs/INDEX.md missing route: "
                    "review-findings.md"
                ],
            )

    def test_index_requires_one_canonical_handoff_source(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.build_valid_tree(root)
            path = root / "templates/project-control-files/docs/INDEX.md"
            source = (
                "- Current handoff: use "
                "`../sdad-state.yaml#current_handoff` when declared.\n"
            )
            path.write_text(path.read_text(encoding="utf-8") + source, encoding="utf-8")

            self.assertIn(
                "templates/project-control-files/docs/INDEX.md must contain exactly "
                "one canonical current-handoff source line",
                self.collect(root),
            )

    def test_canonical_state_identity_uses_exact_parsed_values(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.build_valid_tree(root)
            path = root / "templates/project-control-files/sdad-state.yaml"
            path.write_text(
                path.read_text(encoding="utf-8")
                .replace("  id: bootstrap", "  id: bootstrap-old", 1)
                .replace("validation_for: bootstrap", "validation_for: bootstrap-old", 1),
                encoding="utf-8",
            )

            self.assertIn(
                "canonical state active_packet.id must equal bootstrap",
                self.collect(root),
            )

    def test_handoff_identity_ignores_comment_fence_and_later_section_decoys(
        self,
    ) -> None:
        identity = (
            "## 1. Session Identity\n\n"
            "- Handoff ID: H0001\n"
            "- Active packet: [packet:bootstrap]\n"
        )
        cases = (
            f"```markdown\n{identity}```\n",
            f"<!--\n{identity}-->\n",
            (
                "## 1. Session Identity\n\nNo marker.\n\n"
                "## 2. Notes\n\n- Active packet: [packet:bootstrap]\n\n"
                f"```markdown\n{identity}```\n"
            ),
        )
        for handoff in cases:
            with self.subTest(handoff=handoff), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self.build_valid_tree(root)
                path = (
                    root
                    / "templates/project-control-files/docs/sdad/handoffs/"
                    "YYYY-MM-DD-HNNNN-topic.md"
                )
                path.write_text(handoff, encoding="utf-8")

                self.assertIn(
                    "canonical handoff first Session Identity section must contain "
                    "exactly one H0001 identity and bootstrap marker",
                    self.collect(root),
                )

    def test_active_ledgers_reject_missing_or_malformed_records_with_sentinel(
        self,
    ) -> None:
        cases = (
            (
                "templates/project-control-files/review-findings.md",
                "None currently tracked.\n",
                "None currently tracked.\n- [High] Finding without marker\n",
            ),
            (
                "templates/project-control-files/docs/TODO-Open-Items.md",
                "- [ ] [packet:bootstrap] Active work.",
                "- [ ] [packet:bootstrap]",
            ),
        )
        for relative_path, old, new in cases:
            with self.subTest(path=relative_path), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self.build_valid_tree(root)
                path = root / relative_path
                path.write_text(
                    path.read_text(encoding="utf-8").replace(old, new, 1),
                    encoding="utf-8",
                )

                self.assertIn(
                    f"{relative_path} has a malformed active record",
                    self.collect(root),
                )

    def test_index_requires_each_on_demand_playbook_route(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.build_valid_tree(root)
            path = root / "templates/project-control-files/docs/INDEX.md"
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "sdad/playbooks/advanced-extensions.md\n",
                    "",
                ),
                encoding="utf-8",
            )

            self.assertEqual(
                self.collect(root),
                [
                    "templates/project-control-files/docs/INDEX.md missing route: "
                    "sdad/playbooks/advanced-extensions.md"
                ],
            )


if __name__ == "__main__":
    unittest.main()
