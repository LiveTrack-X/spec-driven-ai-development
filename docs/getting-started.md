# Getting Started With SDAD Protocol

SDAD expands to SPEC-Directed AI Development: a repository-local operating
protocol for AI-assisted development, not a prescribed implementation method or
agent runtime.

The fastest path is the expanded
[Copy-Paste Start Prompt](../README.md#copy-paste-start-prompt). It is identical
to [No-Clone Option 1](no-clone-quick-install.md#option-1-give-this-to-your-ai-agent).
Use that large prompt once for install, upgrade, migration, or repair.

The stable v3.3.1 install sources are pinned by
[`install-sources.json`](../install-sources.json) to immutable behavior baseline
`b3e53b5b8b50196b88c993db90fa92b83689b422`. See the
[v3.3.1 release notes](releases/v3.3.1.md) for the bounded change and evidence.
The pin covers the seven Mini/adapter files. Doctor, instruction audits and
the optional receipt tools run from the Protocol source checkout.

## Choose The Three Controls

Scale determines which persistent control surface is installed. Execution
scope determines how far the AI may work now. Owner gates determine which
protected actions still require the owner.

| Scale | Use when | Default execution boundary | Owner gates |
|---|---|---|---|
| One-shot | Current disposable request | Current request | As applicable |
| Mini | One small evidence-bearing change | `unit` | As applicable |
| Standard | Durable state, multiple sessions, or reviewers | `packet` | Named as applicable |
| Full | Risk-bearing work needs additional controls | `packet` | Named for applicable risks |

The AI should infer scale, execution scope, claim boundary, and owner gates from
the request and repository, then report them with explicit assumptions. Ask
one blocking question at a time if an unresolved fact could materially change
the direction, authority, scope, owner gate or supported claim. Otherwise
proceed with the stated assumptions. The owner may override the inference.

## Install Once

### No-Clone Quick Install

Use [no-clone-quick-install.md](no-clone-quick-install.md) when the target AI can
edit the project but you do not want to clone this repository. Keep the pinned
revision, source path, and SHA-256 from one manifest together.

### Clone Or Download

```bash
git clone https://github.com/LiveTrack-X/spec-driven-ai-development.git
cd spec-driven-ai-development
```

From the SDAD checkout, install one adapter into an existing project directory.
Replace the example destination with the project you want to work on.

```powershell
.\scripts\install-agent-adapter.ps1 codex -TargetPath "C:\Projects\my-app"
```

```bash
bash ./scripts/install-agent-adapter.sh codex "/path/to/my-app"
```

Available targets are Codex (`AGENTS.md`, also natively read by Google
Antigravity, Cursor, Windsurf, Cline, and OpenCode), Claude Code (`CLAUDE.md` or
`claude-rules` -> `.claude/rules/sdad.md`), Gemini CLI (`GEMINI.md`),
Antigravity isolated rule (`antigravity` -> `.agents/rules/sdad.md`), Cursor,
Windsurf (`windsurf`), Cline (`cline`), Copilot Chat, and a generic instruction
file. Do not create all adapters; `AGENTS.md` + `CLAUDE.md` is the clean two-file
pair for multi-tool teams (avoid combining `AGENTS.md` and `GEMINI.md` in
Antigravity workspaces so the kernel is not loaded twice).

The optional `ai-spec-project-start` skill is for install, upgrade, migration,
Doctor, and control-file operations across Codex, Claude Code, Antigravity,
Gemini CLI, and `.agents/skills`-compatible tools (`-Target` / `--target`
accepts `codex`, `claude-code`, `antigravity`, `gemini-cli`, `agents`,
`all-global`, or `workspace`):

```powershell
.\scripts\install-codex-skill.ps1
```

```bash
bash ./scripts/install-codex-skill.sh
```

Ordinary project work follows the installed repository adapter.

## Bootstrap Standard Or Full

Start small: if the project only needs scope and evidence discipline for single
units, install **Mini SDAD** (one instruction file) first and escalate later.
For a new stateful project, start with the compact 4-file core (one installed
adapter, `sdad-state.yaml`, `docs/INDEX.md`, and `SPEC/SPEC-COMPLETE.md`) from
the [control templates](../templates/project-control-files/), then add
`docs/TODO-Open-Items.md`, `review-findings.md`, `docs/Repository-Operating-Rules.md`,
and on-demand `docs/sdad/playbooks/` as multi-session work or policy triggers
require them. Fill in the actual
objective, validation command and supported claim. Preserve existing project
instructions (for example inside `<!-- project-rules:start -->` and
`<!-- project-rules:end -->`) and skip legacy migration files when starting from scratch.

New stateful projects use state `version: 2`:

- `scale: standard | full`
- `execution_scope: unit | packet`
- one executable leaf `active_packet`
- `validation_for` equal to `active_packet.id`
- active TODO and review records carrying the packet ID
- optional packet-bound `current_handoff`
- `routed_docs` as eligible routes, not a read-all order

State v2 has no `intensity` or numeric `autonomy`. It does not create or route
`save-state.md`. Existing projects receive a read-only migration preview before
writes, and v1 inputs remain valid until migration is accepted.

After bootstrap, the fixed startup route is:

```text
adapter -> sdad-state.yaml -> docs/INDEX.md
```

Then inspect current source/tests and the sections required for the task.
For one clear intent, [select one routing row](context-stability.md#select-one-working-route-row).
For combined requests, use all applicable rows and read shared sources once.

Optional product-evidence templates such as `docs/evidence-matrix.md`,
`docs/claim-registry.md`, `docs/artifact-contracts.md`,
`docs/work-packet-state.md`, and `docs/remote-evidence-import.md` are
create-on-demand. Route or create only what the current claim requires.

## Work The First Packet

Use one loop:

```text
Plan -> Route -> Implement -> Verify -> Report
```

An owner gate and a handoff are conditional branches. A review-worthy unit is a
small, coherent evidence slice; a packet may contain related units. Do not stop
for every micro-task inside an approved packet.

For example, a request to fix a CSV export might require the exported file to
reopen with the original column names and row count. Give the agent that
criterion and a representative input. It can choose the tools and check the
result through the normal export command. Report the observed row count and
headers, the input used, and any untested cases. If the result depends on a
customer file you cannot access, keep that criterion open and finish any
independent, authorized checks.

When an agent repeatedly performs the same lookup or requests a reviewer at
each step, inspect the project instructions. From a 3.3 checkout, run
`python scripts/sdad.py instruction-audit "/path/to/my-app/AGENTS.md"` on the
file your agent reads. Use the suggestions to select a change and compare the
result on the same task. See the [instruction audit guide](instruction-audit.md).

## Diagnose With SDAD Doctor

Doctor is checkout-only for stateful Standard or Full projects and any project
that adopts the `sdad-state.yaml` contract:

```text
python <SDAD_CHECKOUT>/scripts/sdad.py --version
python <SDAD_CHECKOUT>/scripts/sdad.py doctor [PROJECT_ROOT] --require-version 3.3.1 [--json] [--strict]
```

Replace `<SDAD_CHECKOUT>` with the actual checkout path. A shell-neutral wrapper
may resolve an operator-configured checkout; do not present PowerShell `$env:`
syntax as portable validation.

The guard identifies Doctor version 3.3.1. Doctor version, state schema version,
and report schema version are separate. Existing v1 JSON calls remain schema 1;
guarded/state-v2 calls use schema 2. `root` and `state_version` may be null when
state cannot be loaded. `--json` emits exactly one versioned JSON document.
`--strict` makes warnings fail policy without changing their severity.

Missing `sdad-state.yaml` produces the completed `state.missing` finding and
exit `1`; fatal invocation or report-construction failure uses exit `2`.

Doctor never executes validation commands. Green proves structural consistency,
not checkout provenance, product correctness, effectiveness, or owner
acceptance.

## Owner Gates And Authorization

Protected actions include release, production, migration, destructive change,
sensitive-data access, auth, money, security, rollback, and risk acceptance.
Execution scope does not bypass them.

Record a conditional owner authorization with Decision, Authorized action,
Packet, Conditions, Source/artifact identity, Expires when, and Evidence required before action. Reuse it
only while those terms and source/artifact identity remain unchanged.

## Daily Recovery

For a fresh session, use adapter -> state -> INDEX. Read a handoff only when
`current_handoff` names one for the active packet. Tool-native sessions,
checkpoints, or memory are conveniences, not SDAD state authority.

Name new handoffs `YYYY-MM-DD-HNNNN-topic.md`. `HNNNN` is the date-scoped
sequence: use the next ID for that date and restart at `H0001` on a new date.
The full date-plus-ID path identifies the checkpoint; only the state pointer
declares it current. Existing unnumbered handoffs remain valid.

Keep facts in their authoritative homes: requirements in SPEC, small non-spec
decisions in implementation notes, hard-to-reverse decisions in ADRs,
unresolved work in TODO/findings, recovery links in handoff, and current state
in `sdad-state.yaml`.

## Migrating From SDAD 3.1

See [autonomy-levels.md](autonomy-levels.md) and
[operating-intensity.md](operating-intensity.md). Legacy numeric autonomy,
operating intensity, Q5 wording, and `save-state.md` stay in migration history,
not the state-v2 first-use path.
