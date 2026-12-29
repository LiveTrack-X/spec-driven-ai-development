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

Collection defaults to a 300-second timeout. Set `--timeout` to a positive
value up to 3,600 seconds. The recorder exits 0 for a passed command, 1 for
any other recorded outcome and 2 for invalid input or a collection error.
The JSON receipt records the command's own exit code separately.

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

## Review one registered run

Use a source checkout that lists `--review-receipt` in its help. After reviewing
and applying a registration, pass the exact path from State v2 `routed_docs`:

```sh
python scripts/sdad_evidence.py --project /path/to/project --review-receipt docs/evidence/P1-check-01.json
```

The command reads just the current state, the selected receipt, its declared
sources and the retained log. It never runs the recorded command or edits a
project. It returns JSON without command arguments, file contents or log text.
The receipt's labels and limits are user-supplied text. Review them before sharing.
The review emits one compact JSON line with readable Unicode on UTF-8 streams
and ASCII escapes on other streams. Both forms decode to the same data.

1. Compare `current_packet`, `receipt_packet`, `requirement` and `scope` with the
   active SPEC. A different packet stays historical even if the bytes match.
   Separately, `validation_relation` compares the active packet ID with
   `validation_for` from the same state revision. A `mismatch` corresponds to
   Doctor's `validation.packet-mismatch`. Review the plan's commands and claims
   before relying on them for the current packet. The original run can still
   be `passed` and `current`. A `matched` ID says nothing about coverage of a
   changed requirement.
2. Read `outcome` and `exit_code` as the original process result. Check
   `source_stability` for changes during the run and `files_since_run` for
   changes after it. For example, a passed CSV check followed by a source edit
   has `outcome: passed` and `files_since_run: changed`. Recheck the edited
   behavior before citing that result for the current implementation.
3. Inspect `sources` for individual reasons. Inspector's raw `source_match`
   prioritizes changes over unknowns and includes changes during execution.
   If a file changed during execution, that observation alone leaves its
   subsequent comparison unknown. A different file can still have a known change.
4. Check `log_match` against the retained bytes only. If `log.total_bytes` is
   positive but `log.bytes` is zero, no output text was retained. `truncated`
   describes retention and `complete` describes whether capture finished.

The read budgets are 64 KiB each for state, receipt and log, 500 state lines,
2 MiB per source and 16 MiB across sources. A failed read can consume its full
allowance. Missing or unreadable source/log files yield `unknown`. Invalid or
unregistered inputs and a changed state or receipt at the final recheck exit
with code 2 and no report. The reads are sequential observations, not an
atomic snapshot. Exit 0 means the review ran, including for a failed command.
Review never grants acceptance or verifies the scope supplied by the author.

## Compare a measured criterion

Protocol 3.3.2 adds an optional numeric review. Check for
`--review-evaluation` in `python scripts/sdad_evidence.py --help`.
Use existing direct checks for routine work. A numeric comparison needs no new
state keys, startup route, service or receipt schema. Ordinary reviews stay unchanged.

1. In the State v2 `active_spec`, put one row under `## Completion Criteria`.
   Start at column zero outside code and comments. The heading must be exact.
   A peer or parent heading ends the section, including an underlined heading.
   Choose a project principle
   that settles a real tradeoff. Name units in the metric keys.

```text
- [eval:size] Preserve all rows before reducing output size | bytes <= 7 | lost = 0
```

2. Measure the same inputs under comparable conditions. For example, this
   small `check.py` compares two serializations of one list. It prints only
   the measurement. A real check should also cover edge cases relevant to the
   principle, such as reordered or corrupted rows.

```python
import json

rows = [1, 2, 3]

def measure(text):
    return {"bytes": len(text.encode()), "lost": len(rows) - len(json.loads(text))}

print(json.dumps({
    "eval": "size",
    "baseline": measure(json.dumps(rows)),
    "observed": measure(json.dumps(rows, separators=(",", ":"))),
}))
```

3. From the Protocol checkout, use a trusted test project with active packet
   `P1`, `validation_for: P1`, the SPEC path below, and the script at its root.
   Include the SPEC and relevant code, tests and inputs in `--file`. Keep secrets
   out of arguments and output. Only the first command runs the measurement.

```sh
python scripts/sdad_evidence.py --project /path/to/project --output run.json --packet P1 --requirement eval:size --scope "Three JSON rows" --file SPEC/SPEC-COMPLETE.md --file check.py --log-bytes 512 -- python check.py
python scripts/sdad_evidence.py --project /path/to/project --preview-connection run.json
```

4. Review the preview and add the exact path to `routed_docs` once. Run the
   following read-only command or select this receipt in Inspector 3.3.2.
   Neither repeats the measurement. Keep the result in its original record.

```sh
python scripts/sdad_evidence.py --project /path/to/project --review-evaluation run.json
```

The example measures 9 bytes and then 7 with zero rows lost. Dropping a row
produces 5 bytes and one lost row, which violates the required condition even if
the program exits zero. A command's exit status and the comparison are separate.

| Comparison | Review exit | Interpretation |
| --- | --- | --- |
| `target_met` | 0 | All declared numeric tests hold for the observed values. |
| `target_missed` | 1 | The first test failed and the required conditions held. |
| `guard_failed` | 1 | A required condition failed, regardless of the goal. |
| `unverified` | 2 | Evidence is insufficient. Check the reason before rerunning. |

If State v2 is invalid or the receipt is malformed or unregistered, the tool
exits 2 without a comparison report. A valid comparison
emits one compact JSON line. Values are decimal strings to preserve precision.
The goal is first, followed by up to four required conditions. Each uses
`name <= number`, `name >= number` or `name = number`. Use a unique 1–64 character
ID starting with an ASCII letter or digit. Metric names start with a letter and
have at most 48 characters. Use ASCII letters, digits, dots, underscores and
hyphens in both. The principle is 1–240 printable characters without pipes.
Use plain decimal numbers with at most 15 integer and 9 fractional digits.

Retain exactly one UTF-8 JSON object of at most 4096 bytes in the merged log.
The `eval` ID and `observed` metric names must match exactly. If supplied,
`baseline` must contain the same metrics. Extra fields, repeated keys, numeric
strings, boolean values, clipped or mixed output leave the result unverified.
Use a baseline to substantiate a change. Meeting an absolute threshold alone
does not establish an improvement.

The reader uses only the selected receipt's declared files. It requires a
successful run, a current packet and a matching `validation_for` ID, stable and
matching sources including the exact active SPEC (up to 64 KiB for comparison),
and a complete matching log. Even an unrelated edit to that SPEC invalidates
the comparison. Use a new receipt for a new run. A result describes one unsigned
sample. The ID links the declared plan to a packet. It does not attest that
the recorded command is still the intended check. Review the command, scope,
representativeness, dependency coverage and owner gates
separately. No control or acceptance status changes.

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

With an Inspector source checkout that supports `--check-reviews`, add that flag
to compare each successfully registered run with the Protocol review. The
Inspector 3.3.2 list and selected-record responses include `validation_for`
and `validation_relation` for the pinned State revision. A legacy project
with no State v2 plan yields `unknown`. The legacy batch response and receipt
v1 schema are unchanged. The checker also changes only the plan ID in a
temporary copy of the current-packet case and confirms a mismatch leaves
the original observation intact. Omit this flag for the released 3.3.0 pair.

With both 3.3.2 checkouts, add `--check-evaluations` to compare the
bundled readers and paired trials in temporary projects. The trials
run a fixed local example and never execute commands from inspected records.
