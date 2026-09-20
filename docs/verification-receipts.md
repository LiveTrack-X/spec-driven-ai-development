# Optional verification recorder

`scripts/sdad_evidence.py` records an explicitly selected command. It never reads
validation declarations to discover or automatically run commands, changes
State v2, or updates TODO/acceptance. It is an optional standalone source tool,
not a new installed adapter requirement or a published engine feature.

```text
python scripts/sdad_evidence.py --project /path/to/project --output docs/evidence/P1-check-01.json --file src/example.py --file tests/test_example.py --packet P1 --requirement R1 --scope "example behavior" --timeout 120 --log-bytes 4096 -- python -m unittest tests.test_example
```

Choose an existing evidence directory. Output and relevant sources use normalized
forward-slash paths relative to `--project`; the output directory must already
exist. `--cwd` is also relative to the project and defaults to `.`. A new JSON
receipt and sibling `.json.log` are created exclusively before running anything.
Existing output/logs and overlap with a declared source are rejected. Nothing
else is written by the recorder; the command itself can modify files.

The command uses `shell=False` and receives no stdin. Its exact argv is stored,
so never place credentials there. Combined stdout/stderr text is retained only
when explicitly requested; default `--log-bytes 0` stores no text. The maximum
is 64 KiB. Byte counts disclose omitted output and the log digest covers only
the retained prefix. No environment dump is collected. A receipt is local,
unsigned evidence and requires review before sharing.

The strict optional format is `schema: sdad.verification-receipt`, integer
`version: 1`. The fields are `id`, `packet`, `requirement`, `scope`, `cwd`,
`command` (`argv`, recorder `python_version`, `platform`), `started_at`,
`ended_at`, `outcome`, `exit_code`, `source_stability`, `sources`, `log`, `limits`.
Each source is `{path, before, after, error}` with `{sha256, size}` identities or
null. The log is `{path, sha256, bytes, total_bytes, truncated, complete}`.

`outcome` preserves `passed`, `failed`, `timeout`, `start_failed`, or
`interrupted`. Only passed/failed have a command exit code; other outcomes use
null. `passed` means exit zero, not requirement satisfaction. Before/after
identities produce `stable`, `changed`, or `unknown`; unknown covers missing,
unsafe, oversized or unreadable files. Capture is limited to 1–32 declared
files of at most 2 MiB each. This does not cover undeclared dependencies or
external state, and a transient change reverted during execution may be missed.

Windows uses a suspended process assigned to a kill-on-close Job Object before
resuming. POSIX uses a separate process group. Both clean up ordinary descendants
on timeout, interruption and root exit. Deliberately detached POSIX children
are outside that boundary. This is not a sandbox: use trusted bounded checks,
not daemons or hostile commands. Abrupt termination may leave an incomplete
placeholder; it is not a success record. Preserve failed attempts and choose a
new output path for retries.

An Inspector supporting this optional schema can read only receipts explicitly
listed as JSON in existing `routed_docs`. That manual selection is not performed
by the recorder. Inspector compares declared source and retained-log identities
without running commands; matched bytes do not promote any status or acceptance.
Keep the receipt as one authoritative run record and link it from the existing
evidence summary when needed rather than copying logs among management files.

## Preview an Inspector connection

After collecting, optionally preview how to select that exact receipt for
Inspector without writing project files or running its command again:

```text
python scripts/sdad_evidence.py --project /path/to/project --preview-connection docs/evidence/P1-check-01.json
```

This separate mode accepts only `--project` and `--preview-connection`. It reads
the explicit receipt (at most 64 KiB) and root `sdad-state.yaml` (at most 64 KiB
and 500 lines, matching Inspector),
validates the strict optional receipt v1 envelope and the existing State v2
contract, and prints JSON. It never searches for receipts, edits a file, creates
Python bytecode in the inspected checkout, or executes a receipt command.
Collection arguments and command argv cannot be combined with preview.

- `registration: already_registered` returns `suggestion: null`; existing
  registration does not bypass receipt/state validation.
- `registration: missing` returns a minimal `suggestion`: one-based `start_line`,
  `delete_count`, `expected_lines`, `replacement_lines`, and an instruction.
  Replace that exact line with the proposed lines only after review. The strings
  retain line endings; all other lines, routes and comments stay untouched.
  Receipt paths are quoted as YAML double-quoted scalars.
  A proposal that would exceed the state byte or line limit is also refused.
- `state_sha256` and `receipt_sha256` identify the bytes read. If the state or
  receipt changed, rerun preview before using its line edit. The command never
  applies an old suggestion automatically.
- Invalid, missing, linked, escaping, oversized or unsupported inputs produce
  exit code 2 and an error on stderr, with no registration proposal on stdout.
  Successful preview returns 0 regardless of the recorded command outcome.
  Inspector's `.env*` path exclusion applies to the receipt, command directory,
  source and log metadata in this preview mode.

The response also labels `current_packet` and `receipt_packet`; a historical
packet or a failed run is not turned into a current success. Preview checks
structure and safe paths, not whether current source/log bytes match. Missing
source/log content can remain unknown in Inspector. Registration only selects
evidence for reading; it does not verify requirements, accept work, update TODO,
or grant execution authority. The existing collection invocation, summary JSON
and outcome exit codes are unchanged.

## Shared conformance checks

Protocol owns the versioned synthetic corpus in
`tests/fixtures/verification-receipts`. Its manifest pins the case data and
portable fixture helper; Protocol and Inspector independently pin that manifest.
Inspector carries an identical test copy, with no runtime dependency or fetch.
The corpus exercises envelope failures, outcomes and incomplete captures,
current/historical/unknown observations, actual synthetic `.env*` metadata paths,
and the 64 KiB/500-line limits on both original and proposed state.
Collection now applies the same `.env*` exclusion as preview and Inspector.

Run `python -m unittest discover -s tests -p test_receipt_conformance.py -v`
in this checkout. For the actual producer-preview-to-reader path, run
`python scripts/validate_receipt_compatibility.py --protocol-checkout /explicit/trusted/protocol-checkout`
from Inspector. This invokes the explicit local preview CLI, checks its state
and receipt hashes, applies its exact suggestion only to a temporary fixture,
then checks Inspector listing, selected and legacy reads, and preview idempotence.
No receipt command is executed. See the corpus README for intentional updates;
digest drift must be investigated before its pins are changed.
