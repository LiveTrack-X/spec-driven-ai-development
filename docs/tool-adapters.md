# Tool Adapters

Status: Active reference

SDAD Protocol (SPEC-Directed AI Development) is tool- and model-neutral. An
adapter is a compact rendering of the same repository runtime kernel, not an
implementation method, agent runtime, orchestrator, or technical enforcement.
After installation, ordinary work follows the adapter -> `sdad-state.yaml` ->
`docs/INDEX.md` route and selects only the source/tests and routed content needed
for the current intent.

## Supported Adapters

| Tool | Adapter file |
| --- | --- |
| Codex / Antigravity / Windsurf / Cline / OpenCode | `AGENTS.md` (shared open `AGENTS.md` standard) |
| Claude Code | `CLAUDE.md` (or `.claude/rules/sdad.md` via `claude-rules`) |
| Google Antigravity (isolated rule) | `AGENTS.md` (recommended shared), `GEMINI.md`, or `.agents/rules/sdad.md` via `antigravity` |
| Gemini CLI | repository-root `GEMINI.md` (or shared `AGENTS.md` via `context.fileName`) |
| Cursor | `.cursor/rules/spec-driven-ai-development.mdc` (or shared `AGENTS.md`) |
| Windsurf / Cline / Roo Code (isolated rule) | `.windsurf/rules/sdad.md` (`windsurf`) or `.clinerules/sdad.md` (`cline`) |
| GitHub Copilot | `.github/copilot-instructions.md` (or shared `AGENTS.md`) |
| Generic AI coding tool | `AI-SESSION-INSTRUCTIONS.md` |

Install one adapter unless the repository intentionally uses multiple tools and
will keep their shared contract synchronized.

### Multi-Tool Sharing Without Duplicate Context

- **Universal 2-file setup (`AGENTS.md` + `CLAUDE.md`)**: covers Codex, Google
  Antigravity, Claude Code, Cursor, Copilot, Windsurf, Cline/Roo Code, and
  OpenCode at once without double-loading. Pass `-SyncProjectRules` or
  `--sync-project-rules` when installing/upgrading the second file to copy any
  custom `<!-- project-rules:start/end -->` block automatically.
- **Avoid Antigravity double-loading**: Google Antigravity automatically loads
  `AGENTS.md`, `GEMINI.md`, and `.agents/rules/*.md` simultaneously (deduplicated
  by file path, 24 KB per-file cap). Keep only **one** of those three in a
  repository.
- **Avoid Claude Code double-loading**: Claude Code loads both `CLAUDE.md` and
  `.claude/rules/*.md`; use `claude-rules` (`.claude/rules/sdad.md`) only when
  you want to keep an existing `CLAUDE.md` separate.
- **Cross-agent `ai-spec-project-start` skill**: `scripts/install-codex-skill.ps1`
  and `scripts/install-codex-skill.sh` support `-Target` / `--target` values
  `codex` (`~/.codex/skills`), `claude-code` (`~/.claude/skills`),
  `antigravity` (`~/.gemini/config/skills`), `gemini-cli` (`~/.gemini/skills`),
  `agents` (`~/.agents/skills`), `all-global`, and `workspace`
  (`<project>/.agents/skills`).

## Install An Adapter

From the Protocol checkout, choose one command for your tool and shell.
Replace the destination with an existing project directory. Each command
installs one adapter. For Standard or Full, follow the
[stateful setup](getting-started.md#bootstrap-standard-or-full) as well.

PowerShell:

```powershell
.\scripts\install-agent-adapter.ps1 -Adapter codex -TargetPath C:\path\to\project
.\scripts\install-agent-adapter.ps1 -Adapter claude-code -TargetPath C:\path\to\project
.\scripts\install-agent-adapter.ps1 -Adapter claude-rules -TargetPath C:\path\to\project
.\scripts\install-agent-adapter.ps1 -Adapter gemini-cli -TargetPath C:\path\to\project
.\scripts\install-agent-adapter.ps1 -Adapter antigravity -TargetPath C:\path\to\project
.\scripts\install-agent-adapter.ps1 -Adapter cursor -TargetPath C:\path\to\project
.\scripts\install-agent-adapter.ps1 -Adapter windsurf -TargetPath C:\path\to\project
.\scripts\install-agent-adapter.ps1 -Adapter cline -TargetPath C:\path\to\project
.\scripts\install-agent-adapter.ps1 -Adapter github-copilot -TargetPath C:\path\to\project
.\scripts\install-agent-adapter.ps1 -Adapter generic -TargetPath C:\path\to\project
```

macOS/Linux:

```bash
./scripts/install-agent-adapter.sh codex /path/to/project
./scripts/install-agent-adapter.sh claude-code /path/to/project
./scripts/install-agent-adapter.sh claude-rules /path/to/project
./scripts/install-agent-adapter.sh gemini-cli /path/to/project
./scripts/install-agent-adapter.sh antigravity /path/to/project
./scripts/install-agent-adapter.sh cursor /path/to/project
./scripts/install-agent-adapter.sh windsurf /path/to/project
./scripts/install-agent-adapter.sh cline /path/to/project
./scripts/install-agent-adapter.sh github-copilot /path/to/project
./scripts/install-agent-adapter.sh generic /path/to/project
```

If a checkout lost executable bits, use Bash explicitly, for example:

```bash
bash ./scripts/install-agent-adapter.sh claude-code /path/to/project
```

The installer refuses to overwrite existing files unless `-Force` or `--force`
is used. When overwriting an existing adapter file that contains one well-formed
`<!-- project-rules:start --> ... <!-- project-rules:end -->` block, `-Force` and
`--force` preserve that custom project-rules block inside the upgraded adapter
unless `-DiscardProjectRules` or `--discard-project-rules` is passed.

## Runtime Contract

The six adapters are rendered from the [runtime kernel](../templates/project-control-files/AGENTS.md).
Change shared instructions there and regenerate the adapter files:

```bash
python scripts/render_agent_surfaces.py --write
```

Check parity without writing:

```bash
python scripts/render_agent_surfaces.py --check
```

## Guidance, Validation, Enforcement, And Decisions

Adapter installation produces guidance, not enforcement. Markdown can record an
authority rule, but it cannot technically block a tool. Use Doctor/tests/CI for
deterministic validation and permissions, hooks, sandboxing, deny rules, branch
protection, release gates, or deployment controls for enforcement. Owner
authorization and acceptance remain owner decisions. None of these layers may
upgrade weak evidence into a stronger claim.

Provider sandbox, policy, permission, trusted-folder, plan, checkpoint, session,
memory, and doctor/health features remain provider facilities. They can help the
workflow but do not become SDAD state, handoff, Doctor, authorization, or
acceptance authority.

## Tool Notes

Gemini CLI reads repository `GEMINI.md` as project context. Use `/memory show`
to inspect what it loaded. `GEMINI_SYSTEM_MD` replaces the system prompt; it is
not the project adapter install path. Gemini headless Plan Mode is not owner
acceptance and cannot bypass an applicable owner gate.

Nested or path-specific Claude, Cursor, Copilot, or Gemini instructions should
be added only after an observed domain-specific failure justifies the extra
always-loaded context.

Provider references:

See [Research Foundations](research-foundations.md) for the primary-source
evidence behind SDAD's cross-provider adapter and control boundaries.

- Claude Code project memory: <https://code.claude.com/docs/en/memory>
- Cursor project rules: <https://cursor.com/docs/rules>
- GitHub Copilot repository instructions:
  <https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/add-custom-instructions/add-repository-instructions>
- Gemini CLI project context: <https://geminicli.com/docs/cli/gemini-md/>

Tool behavior can change. If a tool stops loading the expected path, preserve
the protocol contract and update the adapter path only after verifying the
provider's current official behavior.
