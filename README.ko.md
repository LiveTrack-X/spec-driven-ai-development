# SDAD Protocol

[English](README.md) | [한국어](README.ko.md) | [中文](README.zh.md) | [日本語](README.ja.md)

상태: `3.3.2` 정식 릴리스 · [릴리스 노트](docs/releases/v3.3.2.md)

![SDAD Protocol의 다섯 작업 단계와 출력이 줄어도 행이 누락되면 실패하는 실측 예시](assets/spec-driven-ai-development-infographic.png)

Protocol 소스에서 [작업에 맞는 경로 한 줄 조회](docs/context-stability.md#select-one-working-route-row),
[반복되는 Doctor 진단 묶기](docs/doctor-compact.md),
[검증 기록과 현재 파일 대조](docs/verification-receipts.md#review-one-registered-run),
[에이전트 지침 점검](docs/instruction-audit.md)을 실행할 수 있습니다.

별도 배포되는 [Inspector 3.3.2](https://github.com/LiveTrack-X/sdad-inspector/releases)은
Protocol 3.3.2의 Doctor를 내장합니다.

두 도구 모두 3.3.2부터 선택한 검증 기록의
[목표값과 필수 조건을 실측값과 비교](docs/user-guide.ko.md#판단-원칙과-실측-비교)할 수 있습니다.
간단한 수정은 기존 검사로 확인합니다.

효과는 프로젝트 적합도, 오너의 운영 규율, evidence 품질에 따라 달라집니다.

이 문서는 한국어 안내용 README입니다. 영어 [README.md](README.md)와 영어 기반
`docs/`, `templates/`, `scripts/`가 기준입니다. 내용이 다르면 영어 기준 문서를
우선하세요.

## 무엇인가

SDAD Protocol(SPEC-Directed AI Development)은 AI 보조 개발을 위한 저장소 기반
운영 프로토콜입니다. 특정 구현 방법을 정하거나 에이전트를 실행하지 않고, 여러
AI 도구와 세션에서 범위, validation, evidence, unresolved state, 오너 권한이
일관되게 유지되도록 합니다. Markdown은 권한과 기대를 기록하지만 도구 사용을
기술적으로 차단하지는 않습니다. 실제 강제는 permissions, hooks, sandbox,
branch protection 같은 실행 환경이 담당합니다.

핵심 제어 구분은 간단합니다.

- Scale은 유지할 제어 표면을 정합니다.
- `execution_scope`는 AI가 지금 어디까지 실행할 수 있는지 정합니다.
- owner gate는 어떤 보호 행동에서 반드시 멈춰야 하는지 정합니다.
- validation contract는 어떤 검사가 무엇을 증명하고 무엇을 증명하지 않는지 정합니다.
- `evidence-ready`는 검토 가능한 AI 결과이고, `owner-accepted`는 오너의 최종 수락입니다.

## Core 5 원칙

1. Current beats historical — 현재의 활성 정보가 과거 기록보다 우선합니다.
2. Evidence beats confidence — AI의 확신보다 관찰 가능한 증거가 우선합니다.
3. Active beats interesting — 흥미로운 아이디어보다 승인된 활성 범위가 우선합니다.
4. Owner decision beats AI momentum — AI의 진행 관성보다 오너 결정이 우선합니다.
5. Repeated pain becomes a rule — 반복되는 문제는 규칙·테스트·검증으로 남깁니다.

Compression first. Gates stay real.

여기서 **Current**는 최신 파일이나 시간이 아니라 현재 적용 가능한 Owner 지시와 명시적으로
활성인 저장소 권위를 뜻합니다. Owner가 방향을 바꾸면 에이전트는 영향받은 이전 작업을 멈추고
Plan -> Route로 돌아가 변경을 기록한 뒤 stateful implementation을 재개합니다. Rule 5는 단순히
규칙을 늘리는 뜻이 아니라, 원인을 찾아 가장 작은 강제 가능한 변경과 회귀 증거로 재발을 막고
나중에 Keep/Refine/Merge/Retire하는 피드백 루프입니다.

자세한 실행 의미는 [Implicit Rules Made Explicit](docs/implicit-rules.md)를 참고하세요.

## 빠른 선택

AI가 저장소와 요청을 먼저 검사해 가장 작은 안전한 Scale, `execution_scope`,
owner gate를 추론합니다. 이 판단이 실질적으로 달라지는 불확실성이 남을 때만
추천 답안과 함께 한 가지 질문을 합니다. 사용자는 언제든 추론 결과를 덮어쓸 수 있습니다.

| Scale | 기본 실행 경계 | 기본 제어 |
|---|---|---|
| One-shot | 현재 요청 | 영구 SDAD 파일 없음 |
| Mini | `unit` | 작은 작업을 위한 최소 instruction과 evidence |
| Standard | `packet` | 지속 상태, SPEC, TODO, review, validation |
| Full | `packet` | Standard + release/security/data 등 이름이 명시된 owner gates |

Scale과 위험 권한은 별개입니다. 작은 작업도 위험 행동에는 gate가 필요하고,
Full이라고 해서 보호 행동이 자동 승인되지는 않습니다.

## 하나의 작업 루프

모든 Scale은 하나의 5단계 루프를 사용합니다.

1. Plan — 목표, 범위, acceptance, 증거를 정합니다.
2. Route — state와 `docs/INDEX.md`에서 지금 필요한 정보만 고릅니다.
3. Implement — 작고 리뷰 가능한 단위로 변경합니다.
4. Verify — validation을 실행하고 결과와 한계를 수집합니다.
5. Report — evidence-ready 결과, 위험, 미검증 항목을 보고합니다.

Owner Gate와 Handoff는 항상 추가되는 단계가 아니라 조건부 checkpoint입니다.
보호 행동이 있으면 gate에서 멈추고, 다음 세션으로 넘겨야 할 때만 handoff를 만듭니다.

## 컨텍스트와 연속성

Standard/Full 시작 경로는 tool adapter -> `sdad-state.yaml` -> `docs/INDEX.md`입니다.
`routed_docs`는 시작할 때 전부 읽는 목록이 아니라 현재 packet에서 선택할 수 있는
문서 집합입니다. 에이전트는 현재 intent에 필요한 문서만 읽고 실제로 읽은 경로를
보고해야 합니다.

컨텍스트가 불어나지 않도록 세 가지를 지킵니다. `docs/INDEX.md`는 packet 배너나 상태 이력이
없는 정적 라우터이고, active SPEC은 새 SPEC 파일을 덧붙이지 않고 제자리에서 갱신하는
living document이며, `routed_docs`는 현재 packet에 필요한 것만 둡니다. State v2 Doctor는
`routed_docs`가 24개를 넘으면 `state.routes.over-budget`, `docs/INDEX.md`가 120줄 또는
8,000자를 넘으면 `index.router-over-budget`을 경고합니다.

active SPEC의 acceptance와 owner gate가 그대로인 작은 수정은 micro-fix fast path로
새 packet이나 evidence 파일 없이 제자리에서 검증하고, 보고도 변경 사항 · 검증/생략 ·
한계/다음 단계로 짧게 남깁니다.

state v2에서는 `current_handoff`가 유일한 선택적 현재 연속성 포인터입니다.
`save-state.md`는 v3.1 프로젝트를 옮길 때만 사용하는 legacy migration 입력이며,
현재 상태의 두 번째 source of truth가 아닙니다.

큰 Copy-Paste/bootstrap 프롬프트는 설치 또는 업그레이드 때 한 번만 사용합니다.
설치 후의 일반 작업에서는 그 프롬프트를 매 세션 다시 붙여 넣지 말고 adapter,
state, INDEX를 따릅니다. 도구 자체의 session/checkpoint/doctor 기능은 편의 기능 또는
도구 진단일 뿐 SDAD state, handoff, Doctor의 권위를 대신하지 않습니다.

## Owner gate와 사전 승인

같은 승인을 반복해서 묻지 않도록 조건부 사전 승인을 기록할 수 있습니다.

```text
Decision:
Authorized action:
Packet:
Conditions:
Expires when:
Evidence required before action:
```

승인은 `Authorized action`, `Packet`, `Conditions`, `Evidence required before action`이
그대로이고, 승인 후 source가 변경되지 않았으며, `Expires when`에 도달하지 않은 동안만
재사용합니다. 이 중 하나라도 달라지면 다시 오너 결정을 받아야 합니다.

## Evidence와 완료 주장

- Doctor green: 구조와 선언의 일관성만 확인합니다.
- task benchmark 성공: 지정한 작업을 성공했다는 증거입니다.
- controlled comparison 성공: 이전 방식보다 실제로 낫다는 주장에 필요한 증거입니다.

Doctor나 unit test만으로 생산성 향상, 정확성, 오너 수락을 주장하지 않습니다.
AI는 변경 파일, 실행한 검사, 문서 확인, 한계, 미검증 항목, 열린 finding을 포함한
`evidence-ready` 보고를 제출합니다. 최종 완료는 오너가 `owner-accepted`로 수락해야 합니다.

## 빠른 시작

처음에는 [docs/getting-started.md](docs/getting-started.md)를 읽으세요. 저장소를
클론하지 않고 시작하려면 [docs/no-clone-quick-install.md](docs/no-clone-quick-install.md),
작은 프로젝트라면 [docs/mini-sdad.md](docs/mini-sdad.md)를 사용하세요.

자세한 한국어 설명과 문제 해결은 [docs/user-guide.ko.md](docs/user-guide.ko.md),
적합도는 [docs/fit-assessment.md](docs/fit-assessment.md), 유지 비용은
[docs/maintenance-cost.md](docs/maintenance-cost.md)를 참고하세요.

도구별 adapter (도구마다 하나만 설치):

- Codex, OpenCode: `AGENTS.md` + `ai-spec-project-start` skill
- Claude Code: `CLAUDE.md` 또는 모듈형 `.claude/rules/sdad.md`
- Gemini CLI: `GEMINI.md`
- Google Antigravity: `AGENTS.md` 또는 모듈형 `.agents/rules/sdad.md`
- Cursor: `.cursor/rules/spec-driven-ai-development.mdc`
- GitHub Copilot: `.github/copilot-instructions.md`
- Windsurf: `.windsurf/rules/sdad.md`
- Cline/Roo Code: `.clinerules/sdad.md`
- Generic AI tool: `AI-SESSION-INSTRUCTIONS.md`

여러 도구를 함께 쓰는 팀은 `AGENTS.md` + `CLAUDE.md` 조합이면 대부분의 에이전트를 덮습니다.
Antigravity는 `AGENTS.md`와 `GEMINI.md`를, Claude Code는 `CLAUDE.md`와 `.claude/rules/`를
함께 읽으므로 같은 규칙을 두 번 넣지 마세요. 설치 스크립트가 이 중복을 경고합니다.
프로젝트 고유 규칙은 `<!-- project-rules:start -->`와 `<!-- project-rules:end -->` 사이에 두면
`-Force`/`--force` 재설치에도 보존되고, `-SyncProjectRules`/`--sync-project-rules`로 다른
adapter에 복사됩니다. `ai-spec-project-start` skill은 `-Target`/`--target`으로 Codex 외에
Claude Code, Antigravity, Gemini CLI에도 설치할 수 있습니다.

Claude.ai나 ChatGPT web처럼 project filesystem을 편집할 수 없는 chat-only 환경에서는
계획만 할 수 있으며 adapter를 설치했다고 주장하면 안 됩니다.

## 문제 해결 FAQ

- 정확한 SDAD 명령어나 skill 이름을 모르면 자연어로 요청하세요. AI는 interpreted intent,
  Scale, `execution_scope`, evidence, owner gate를 짧게 밝힙니다.
- 승인 요청이 잦으면 `execution_scope: packet`인지 확인하세요. release 같은 보호 행동은
  별도의 gate로 남습니다.
- AI가 done이라고만 하면 `evidence-ready` 보고와 오너 수락 상태를 구분하게 하세요.
- 다음 세션이 맥락을 잃으면 `current_handoff`와 packet marker가 일치하는지 확인하세요.
- blocking 질문은 저장소 증거를 먼저 검사한 뒤 결정에 필요한 한 가지로 제한하세요.
- 한 packet 안에서는 리뷰 의미가 있는 개발 단위를 이어서 처리하고 증거와 함께 멈춥니다.

## 주요 문서

- [docs/owners-guide.md](docs/owners-guide.md): 오너용 빠른 도입 가이드
- [docs/ai-work-loop.md](docs/ai-work-loop.md): 단일 실행 루프
- [docs/session-handoff.md](docs/session-handoff.md): 조건부 handoff와 연속성
- [docs/implementation-notes.md](docs/implementation-notes.md): 명세 밖 구현 판단
- [docs/pattern-catalog.md](docs/pattern-catalog.md): 패턴 카탈로그

## 검증

```bash
python scripts/validate_repo.py
python -m unittest discover -s tests -v
git diff --check
```

## v3.1에서 마이그레이션하는 경우

v3.1의 Level 0 Ask-first, Level 1 Unit Autonomy, Level 2 Work Packet Autonomy,
Level 3 Session Autonomy, Level 4 Release-gated Autonomy는 새 상태 필드가 아닙니다.
실행 경계는 `unit | packet`, 보호 권한은 owner gates로 분리하세요. Q5는 질문 의식이
아니라 위험을 추론하는 과거 표현입니다. operating intensity도 state v2에서 제거됐습니다.
기존 `save-state.md`, [docs/operating-intensity.md](docs/operating-intensity.md),
[docs/autonomy-levels.md](docs/autonomy-levels.md)는 migration/history 참고용입니다.
Full SDAD / High, 고급 확장 같은 표현은 새 프로젝트의 실행 계약으로 복사하지 마세요.

## 라이선스

MIT. 자세한 내용은 [LICENSE](LICENSE)를 참고하세요.
