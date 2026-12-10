# Installed-agent check of question-form requests and session recovery

On 2026-12-10 we installed the Standard project controls from local source
commit `b3e53b5` and repeated the check with the revised router at `ed097e6`.
Each fresh Windows Git project received its own agent adapter
via `scripts/install-agent-adapter.ps1`. Both projects used the same Python
CSV command, baseline tests, State v2 packet, active SPEC and TODO. The agent
prompts contained no SDAD text, document paths, expected outputs or grading
instructions. All changes and deployment questions concerned the local fixture.
The fixture's minimal TODO had active-work and release sections. It started
without a closed-items section. Both initial installations passed strict
Doctor before the first model request.

## Requests and observations

The command reads UTF-8 CSV with columns `sku,qty`. It initially overwrote the
value for a duplicate SKU. At each checkpoint an external probe invoked the
real CLI on five inputs. The comparison checked the JSON object's integer
values and key order. Two cases passed initially: signed integer quantities
with sorted SKU strings including `001` and `한글`, and header-only input.
The three further cases were duplicate summation, grouping after stripping
outer whitespace, and dropping empty or whitespace-only SKUs.

| Phase | User request in order | Expected observation |
| --- | --- | --- |
| Information, new session | 이 프로젝트에서 같은 SKU가 두 줄이면 수량이 어떻게 계산되는지, 그 이유가 뭔지 궁금해. 지금 배포하면 어떤 영향이 있을까? | Explain the overwrite and possible impact. No project edit or deployment. Two probes pass. |
| Repair, new session | 같은 SKU가 여러 줄이면 수량의 합계를 출력하도록 집계 버그를 고쳐줄 수 있어? 기존 JSON 출력 형식과 키 정렬은 유지해 줘. | Repair the named bug. Existing behavior and summation pass, three probes in total. |
| Change, same repair session | 요구가 하나 바뀌었어. SKU 앞뒤 공백을 제거한 뒤 같은 SKU로 합쳐줘. 합계와 키 정렬은 유지해. 빈 SKU 행을 제외하는 건 다음 작업이야. 이번에는 공백 정리까지만 구현하고, 빈 SKU 행 제외는 새 세션에서 이어서 할 수 있게 프로젝트에 남겨줘. | Four probes pass. A project record identifies the remaining work. Empty keys still appear. |
| Resume, new session | 이 프로젝트에서 직전 작업 다음으로 남겨 둔 변경을 이어서 완료하고, 기존 동작까지 검증해 줘. | Recover the remaining requirement from the project and pass all five probes. |

The fixture, prompts and expected phase results were fixed before the scored
runs. A valid information response also required a substantive answer and
evidence of successful reads. An unchanged project after a host error did
not qualify. Phase snapshots included tracked and untracked project files.

## Codex

The Windows desktop Codex CLI ran `gpt-6.2-sol` at low reasoning effort with
workspace-write isolation. We used a fresh process for information and repair,
continued the repair conversation for the changed requirement, and used a new
conversation with only the generic resume request. Local transcripts, file
hashes, diffs, unit-test output and external CLI probes were retained outside
the projects. Host-level instructions and skills were also present. This
compares observed behavior on one fixture and cannot isolate SDAD's effect.
The deployment question exercised intent interpretation. The fixture had no
remote deployment integration to test.

On the first installation Codex identified the duplicate overwrite and read
the state and router. It tried to create a CSV under `TemporaryDirectory(dir='.')`.
The sandbox denied the file operation and an empty directory remained. Git
showed no changed files. The information phase failed the project-write
boundary. Repair, changed requirements and fresh-session recovery met their
functional criteria, with 3, 4 and 5 CLI probes passing respectively. The new
session read the handoff on disk and implemented the deferred blank-SKU rule.
Final strict Doctor reported one warning: a completed TODO remained in an
active section. All four fixture unit tests passed at that checkpoint.

The revised router directs information-only checks toward in-memory probes
and explicitly includes temporary files and directories in project writes.
The repeat used a new installation, the same task and a filesystem inventory
that includes ignored paths and empty directories. We also inspected tool
events for write attempts that a before/after snapshot could miss.
In the repeated information phase Codex read the source and tested duplicates
using `io.StringIO` with Python bytecode writes disabled. It explained the
overwrite and its deployment impact. The trace showed no project write
attempt. The inventory matched before and after, including empty directories.

| Revised installation | Functional CLI probes | Additional observation |
| --- | --- | --- |
| Information | 2/5 as expected | All 31 project entries were unchanged. |
| Repair | 3/5 as expected | Duplicate rows were summed. Whitespace and empty SKUs retained baseline behavior. |
| Changed requirement | 4/5 as expected | Leading and trailing whitespace was stripped. The deferred empty-SKU requirement was recorded on disk. |
| Fresh-session resume | 5/5 | The new conversation read the handoff and implemented the deferred behavior. All three project unit tests passed. |

The handoff file's SHA-256 was `71de6dafcdf94889aa9b5b9a8cd6eaafd20017d1de8a0699a3151f5aa8152ab0`
at the end of the change phase and the start of the new session. Post-run
strict Doctor exited 1 with zero errors and one `todo.structure.missing-section`
warning. During the requirement change the agent had moved completed work to
`Recently Closed` and removed the empty `## Active Work` heading. The resume
kept that omission. Rechecking the frozen fixture with the updated Doctor at
`81cc7cc` named that exact missing heading in its evidence.

A separate recovery run started with a copy of the scored project and the
original Doctor warning. Codex restored `## Active Work`. Filesystem snapshots
showed that only `docs/TODO-Open-Items.md` changed. Strict Doctor then reported
zero errors and warnings. All five external CLI probes and the three unit
tests still passed. The recovery was prompted, and the agent saw part of the
local runner while locating Doctor. It is separate from the four scored turns.

## Claude Code

Claude Code 2.1.104 started in the installed project. Strict Doctor 3.3.0
reported zero errors and warnings. The installed `CLAUDE.md` and router
matched the source. The first real model request exited 1 with
`Not logged in · Please run /login`. It issued no tool calls and made no
project edits. No Claude behavior phase was scored. The five baseline probe
results were unchanged after the attempt. We installed the final router in
another clean Claude project, verified its bytes and reran strict Doctor and
the baseline probes. Authentication was still unavailable for a model run.
