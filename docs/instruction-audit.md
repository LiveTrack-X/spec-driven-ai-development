# Review a project's agent instructions

Use this optional command when work traces show repeated lookups or reviews,
or when changing the model that reads a project instruction file. It runs
locally using the Python interpreter from your SDAD checkout.

```sh
python scripts/sdad.py instruction-audit "/path/to/project/AGENTS.md"
python scripts/sdad.py instruction-audit "/path/to/project/CLAUDE.md" --json
```

Select one local UTF-8 `.md` or `.mdc` file up to 50,000 bytes. Use a
relative or absolute path without `..` segments. A line flagged for review is a
candidate for a human decision. Read it in context before changing anything.
The JSON report includes the location, reason and suggested change. Findings are
advisory, so a completed audit exits with code 0 even when it finds candidates.
Invalid input exits with code 2. The report counts all matches and includes
details for the first 100.
The checker uses English and Korean wording patterns. A clean result leaves
questions of completeness, conflicting instructions and agent behavior open.

## Decide what to change

Suppose an instruction says “Always double-check your work.” For a data
export, specify a result that can be checked through the real entry point:
“Reopen the exported CSV and compare its headers and row count with the input.”
If the underlying issue recurs, encode that comparison in a regression test.

Preserve project facts and dependencies. A release may require approval for
the exact artifact before publication. A reviewer may need independent
context for that decision. Both instructions tell the agent when the extra
work changes what it may do or claim.

To evaluate a revision, run the same representative task with each instruction
file under the same model, permissions, tools and limits. Compare the result
with its acceptance criteria, including required approvals. Then compare
elapsed time, tool calls and any measured cost. Repeated runs help when
outcomes vary. Record the task and model alongside any reported difference.

## Inspect the SDAD source inventory

The [source inventory at 587a7de](field-notes/instruction-inventory-587a7de.csv)
lists all tracked Markdown and MDC files at that commit, both example and
template state YAMLs, the skill's host metadata and the install manifest.
Each row records the blob ID, byte count, intended reader, load mode and origin.
For example, the Codex and Claude Code adapters each occupy 5,808 bytes. A project
selects the adapter for its host. The full bootstrap skill is a separate
14,893-byte blob whose body loads when invoked. The load modes describe
the documented routes. Actual session reads, tokens, latency and cost require
runtime measurements.

Run this from the repository root to reproduce the path, object ID and size
columns, including files under hidden adapter directories:

```sh
git ls-tree -rl 587a7de | rg '(\.mdc?$|sdad-state\.yaml$|skills/ai-spec-project-start/agents/openai\.yaml$|install-sources\.json$)'
```
