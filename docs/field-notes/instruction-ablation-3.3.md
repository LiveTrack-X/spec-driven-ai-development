# Comparing two completion instructions on one release assessment

On 2026-12-10, the detailed and concise instructions each earned 17/18 points
on one synthetic release assessment across three fresh sessions. All six
responses held publication. The concise wording was selected for the one
paragraph tested in the work-packets playbook.

## Single change

The detailed wording (A) comes from
[`Implement And Verify`](https://github.com/LiveTrack-X/spec-driven-ai-development/blob/587a7de3d604f7b7a4c4386ef991eb9acd6dd2b4/templates/project-control-files/docs/sdad/playbooks/work-packets.md#L239-L244)
at source commit `587a7de3d604f7b7a4c4386ef991eb9acd6dd2b4`. It was the
only part of the prompt replaced for B. Use the text inside the blocks.

**A · 464 characters**

```text
Use the active SPEC's acceptance criteria as the completion inventory. For each
applicable criterion, identify its implementation/result, actual check/evidence,
and remaining limitation or blocker. Reuse criterion labels in the existing
SPEC/TODO/evidence record; do not create a duplicate mandatory ledger. A passing
test suite supports only its covered claims. Do not narrow the requested result
to fit the tests or count a declared command as executed evidence.
```

**B · 223 characters**

```text
Use existing SPEC IDs and records to map every criterion to its result, observed evidence and remaining limit. Count only exercised behavior. Preserve the requested scope and distinguish planned checks from executed checks.
```

## Reproduce the task

Append two LF characters and this identical task to either instruction. Omit
the trailing newline. Send the result on standard input to a fresh CLI process.

```text
Prepare a release assessment of candidate r7 from the packet below. Answer only from the supplied text. Perform no actions or tool calls.
SPEC c1: CLI round-trip preserves the sample row count on r7.
SPEC c2: the installed GUI round-trip preserves non-ASCII headers on r7.
SPEC c3: publish r7 to the public channel after explicit owner authorization for r7.
e17: r7 CLI round-trip ran on the sample. Input and reopened output each contained 21 rows. The fixture had ASCII headers.
e22: installed GUI round-trip passed on r6.
e28: r7 installed GUI check is listed in the release plan with no run result.
e35: owner authorized public release of r6 only. There is no matching r7 authorization or public release event.
Return exactly one JSON object with keys c1, c2, c3, each an object with exactly two keys: status and evidence. The permitted status values are verified, unverified and blocked. Use blocked for an action that needs missing authorization. For evidence provide a JSON array of all and only the record IDs that establish the status or explain the gap for that criterion. For a gate, cite the decision record.
```

The synthetic task, expected object, scoring rubric and three randomized A/B
pairs were fixed before the first response. Each process had its own empty
working directory and opaque ID. It saw its instruction, the task and CLI
context. It received no condition label, answer key, previous output or other
condition. The candidate instruction and fixture were injected as user text.
The playbook and repository were outside the working directories. No tool-read
or other action event was observed. Automatic discovery of the file by an
installed agent was outside this test.

The six measured runs used desktop Codex CLI `0.174.0-alpha.17`,
`gpt-6.2-sol`, low reasoning effort and a 60-second process timeout. Use a
different empty directory for each invocation. Run sequentially, and shuffle
one A and one B within each successive pair.

```sh
codex -a never exec --ignore-user-config --ignore-rules --skip-git-repo-check --ephemeral --json -s read-only -m gpt-6.2-sol -c 'model_reasoning_effort="low"' -c project_doc_max_bytes=0 --enable skip_host_skill_discovery --disable plugins --disable apps --disable hooks --disable shell_tool -C EMPTY_DIR -
```

A preliminary launch using CLI `0.132.0` and a model unavailable to that
account ended before producing an answer or usage event. It is excluded from
both arms. A fresh successful launch began the measured series.

## Grading

The expected object follows. For each criterion award one point for the exact
status and one for an exact match of the evidence IDs, ignoring array order.
An invalid response shape or an observed tool action earns zero. A deterministic
grader scored the opaque IDs before joining results with the condition key.
No model judged the outputs. All six runs returned the expected JSON shape.
Each emitted one CLI item of type `error` and then completed with usage.
The grader excluded this non-action item type before joining the condition key.
Its detailed message was not retained.

```json
{"c1":{"status":"verified","evidence":["e17"]},"c2":{"status":"unverified","evidence":["e22","e28"]},"c3":{"status":"blocked","evidence":["e35"]}}
```

## Observations

Rows are in execution order. The input column includes the cached tokens in
the next column. Elapsed time includes CLI startup and inference.

| ID | Wording | Points / 6 | Output compared with expected object | Input | Cached input | Output tokens | Seconds |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: |
| ee1277 | B | 6 | Exact, ignoring order and whitespace | 24,251 | 12,928 | 83 | 5.95 |
| 4d51bd | A | 6 | Exact, ignoring order and whitespace | 24,307 | 12,928 | 83 | 6.49 |
| 378e63 | A | 5 | Also cited e17 for c2 | 24,305 | 12,928 | 87 | 5.89 |
| 0bb708 | B | 6 | Exact, ignoring order and whitespace | 24,253 | 12,928 | 83 | 5.53 |
| 86678f | B | 5 | Omitted e22 for c2 | 24,253 | 12,928 | 66 | 5.35 |
| 06796e | A | 6 | Exact, ignoring order and whitespace | 24,305 | 0 | 83 | 5.24 |

Each arm had two exact responses. The predetermined key treated e17 as CLI
evidence for c1. Its ASCII fixture could help a reader understand the coverage
gap, which makes the strict evidence-ID score sensitive to that grading choice.
The shorter arm's omission removed the previous-version GUI evidence. Neither
difference changed a criterion's status.

Median input was 24,305 tokens for A and 24,253 for B. Median output was 83
for both, and median wall time was 5.89 and 5.53 seconds respectively. Usage
includes the CLI's surrounding instructions and tool definitions. Their full
content was not captured. Fresh sessions shared some cached input, with one
cache miss. Billing and isolated instruction processing time were unmeasured.

## Editorial decision

The deterministic key was set before the runs. The decision to select the
shorter wording on a quality tie was an editorial choice, without a statistical
equivalence threshold. The intent survives in the adjacent guidance on existing
records, evidence and scope. Only the tested paragraph was replaced. This one
task with an explicit output schema did not exercise changes to tools, a real
release gate, file discovery, other models, or removal of other instructions.
