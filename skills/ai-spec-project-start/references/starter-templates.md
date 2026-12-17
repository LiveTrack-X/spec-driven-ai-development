# Starter Templates

Use this reference only for Standard/Full bootstrap or control-plane repair.
Adapt project paths and commands; preserve existing owner decisions.

## Scale Output

- One-shot: no project files.
- Mini: one tool-specific instruction file.
- Standard: one full adapter plus the compact core below.
- Full: Standard core plus only the risk/evidence files needed by active gates.

## Single-Responsibility Control Plane

| Surface | Owns | Must not own |
| --- | --- | --- |
| Tool adapter | always-loaded safety, execution, stop, source/evidence kernel | long procedures or file catalog |
| `sdad-state.yaml` | current packet, gates, commands, routed docs | history or prose policy |
| `docs/INDEX.md` | trigger-to-file routing | workflow explanation |
| Operating rules | durable policy | mandatory startup or live state |
| Playbooks | on-demand procedures | current facts |
| SPEC/TODO/findings/notes | authoritative current work state | copied chat transcripts |
| Handoff | cross-session recovery | live state or behavior authority |
| Evidence/claim files | scoped proof and claim status | unrelated setup ceremony |

## Minimum Standard Tree

```text
<tool adapter>
sdad-state.yaml
docs/
  INDEX.md
  Repository-Operating-Rules.md
  TODO-Open-Items.md
  implementation-notes.md
  sdad/playbooks/
    context-and-data.md
    work-packets.md
    coordination-and-decision-trace.md
    evidence-and-risk-gates.md
    documentation-and-handoff.md
    advanced-extensions.md
SPEC/
  SPEC-COMPLETE.md
  adr/ADR-0001-template.md
review-findings.md
```

Handoffs, optional product-evidence ledgers, and unused playbooks are
create-on-demand: a lightweight Standard project can start with the 4-file core
(`<tool adapter>`, `sdad-state.yaml`, `docs/INDEX.md`, `SPEC/SPEC-COMPLETE.md`)
and add `docs/TODO-Open-Items.md`, `review-findings.md`,
`docs/Repository-Operating-Rules.md`, and triggered playbooks as work grows.

When a source checkout is available, use the exact files under
`templates/project-control-files/`. When only the installed skill is
available, render the compact schemas below and the semantic clauses from
`references/runtime-contract.md`; also read `references/implicit-rules.md` for
the canonical Core 5.

## Active State Schema

```yaml
version: 2
updated: YYYY-MM-DD
scale: standard
execution_scope: packet
active_spec: SPEC/SPEC-COMPLETE.md
active_packet:
  id: bootstrap
  objective: Replace with the current evidence-ready objective.
  # Current dominant checkpoint only; keep evidence and acceptance history elsewhere.
  status: not_started
validation_for: bootstrap
# current_handoff: docs/sdad/handoffs/YYYY-MM-DD-HNNNN-topic.md
owner_gates: []
validation:
  - command: Replace with the project validation command.
    proves: Replace with the claim this command supports.
routed_docs:
  - docs/TODO-Open-Items.md
  - review-findings.md
```

Keep this file below 80 lines and 2,000 characters. `routed_docs` lists eligible
current-packet selections; intent chooses the path or targeted content actually
read. Omit a live `current_handoff` unless the named checkpoint exists.

## INDEX Schema

Keep INDEX below 80 lines and 4,000 characters. Include:

1. state -> INDEX -> current source/tests as the fixed read path;
2. a Working Route table for implement, review, docs, owner gates, claims,
   handoff, and historical/reference triggers;
3. an on-demand policy/playbook route;
4. a write route for SPEC, TODO, findings, notes, ADR, evidence, and continuity;
5. a compact authority-by-fact-type map;
6. an active catalog and maintenance budget.

The first `## Active Catalog` contains exactly once:

```markdown
- Current handoff: use `../sdad-state.yaml#current_handoff` when declared.
```

The canonical template is
`templates/project-control-files/docs/INDEX.md`. INDEX is routing-only.

## Adapter Contract

Install exactly one adapter at the host tool's native path. Every full adapter
must be self-contained and include:

- progressive state -> INDEX -> on-demand rule routing;
- scale, execution-scope, and owner-gate boundaries;
- sensitive-data pre-read boundary;
- source-of-truth and evidence/claim limits;
- stop conditions;
- compact finish and state-declared handoff triggers.

Do not add runtime includes unless the host tool is proven to load them. Keep
the rendered adapter below 120 lines and 6,000 characters.

## Core Rules And Playbooks

Use the canonical files under
`templates/project-control-files/docs/Repository-Operating-Rules.md` and
`templates/project-control-files/docs/sdad/playbooks/`.

For installed-skill fallback, keep this exact compact block in the adapter and
operating rulebook while leaving Extended Rules on demand:

1. Current beats historical.
2. Evidence beats confidence.
3. Active beats interesting.
4. Owner decision beats AI momentum.
5. Repeated pain becomes a rule.

Compression first. Gates stay real.

The rulebook owns durable policy only. Playbooks own:

- large/private context handling;
- scale, execution-scope, packet, delegation, and clarification procedure;
- owner gates, evidence, parity, and release boundaries;
- documentation, control-file budget, state, and handoff procedure;
- advanced harness/eval/memory-loop fit gates.

Do not duplicate the Mandatory Start or intent router in the rulebook.

## Current Work Files

Create short current-state files:

- `SPEC/SPEC-COMPLETE.md`: product baseline and active acceptance criteria;
- `docs/TODO-Open-Items.md`: open work and next action only;
- `review-findings.md`: unresolved defects, failed checks, and risk only;
- `docs/implementation-notes.md`: durable spec-unstated choices only.

For stateful work, `active_spec` is the single normative SPEC entrypoint and
`SPEC-COMPLETE.md` is an integrated baseline rather than immutable final truth.
A SPEC supplied as current requirements is a change request unless the owner
limits it to review/draft/reference; reconcile it before affected work. A merely discovered SPEC
remains a proposal only when non-authoritative and nonconflicting. Record the
accepted amendment, supplement, or replacement with baseline revision and
effective packet; reject lineage cycles or implicit overlapping precedence and
keep normative supplements repository-local. Material or post-acceptance
changes use a new packet ID and validation.

Give new durable implementation notes never-reused `IMPL-NNNN` IDs. When the
file grows, classify entries by current effect, promote normative facts to SPEC,
hard-to-reverse rationale to ADR, and unresolved work to TODO/findings. Split
remaining notes by topic, leaving the main file as a compact router; existing
unnumbered entries remain valid.

Use ADRs sparingly. Archive closed history rather than growing active journals.

Use exact active-ledger forms. The TODO template contains `## Active Work`,
`## Release / Production Readiness`, and `## Recently Closed`; each active
checkbox carries the packet marker:

```markdown
- [ ] [packet:bootstrap] Replace with active work.
```

Review keeps `## Active Findings` with prose `None currently tracked.` when
empty, `## Future / Deferred Findings` for intact noncurrent-packet findings
with revisit triggers, and `## Recently Closed` for resolved history.

Both legal open-finding forms are shown here outside the active ledger section:

```markdown
- [High] [packet:bootstrap] Replace with a classified finding.
- [packet:bootstrap] Replace with an unclassified finding.
```

## Optional Current Handoff

Create a compact recovery checkpoint only for actual cross-session/tool/person
continuity that would be expensive to reconstruct. Declare its path as
`current_handoff` in state. Name it `YYYY-MM-DD-HNNNN-topic.md`; use the next
never-reused, zero-padded `HNNNN` for that same date, restarting at `H0001` on a
new date. The full date-plus-ID pair is the identity; only `current_handoff`
declares currentness. Existing unnumbered handoffs remain valid. Its exact
identity start is:

```markdown
## 1. Session Identity

- Handoff ID: H0001
- Active packet: [packet:bootstrap]
```

The handoff links to state, SPEC, TODO/findings, notes/ADRs, and bounded evidence;
it does not duplicate those authorities. The ID must match the filename; only
the state pointer declares currentness. Remove or replace the pointer when the
packet changes, and resolve parallel ID collisions before merge.

## Optional Evidence Files

Create only when an active claim needs the boundary:

- `docs/evidence-matrix.md`;
- `docs/claim-registry.md`;
- `docs/artifact-contracts.md`;
- `docs/work-packet-state.md` (optional Delivery Readiness Model);
- `docs/remote-evidence-import.md`.

A missing optional file is not a setup failure when no corresponding claim
exists.

## Merge Safety

Before writing:

1. inspect existing tool instructions and control files;
2. show collisions and proposed changes;
3. preserve project-specific commands, constraints, and owner decisions;
4. do not overwrite without authorization;
5. validate the installed adapter and routed files from outside the template
   source when packaging is part of the claim.

## Bootstrap Handoff

Report the chosen scale/tool, created or merged files, active packet, validation
commands, optional files intentionally omitted, remaining owner gates, and the
first concrete next step.
