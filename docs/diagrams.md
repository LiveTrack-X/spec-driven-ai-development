# Diagrams

Status: Active reference

## One Work Loop

```mermaid
flowchart LR
    P["Plan\noutcome, scope, evidence"] --> R["Route\nstate -> INDEX -> targeted context"]
    R --> A{"Protected action in scope?"}
    A -- "No" --> I["Implement\nsmall reviewable changes"]
    A -- "Yes" --> B{"Current permission and conditions met?"}
    B -- "Yes" --> I
    B -- "No" --> S["Pause that action and report the decision needed"]
    I --> V["Verify\nrun checks, bound claims"]
    V --> O["Report\nevidence, limits, risk"]
    O --> H{"Continuity needed?"}
    H -- "Yes" --> C["Handoff\nlinks and last observed results"]
    H -- "No" --> N["Next unit or packet"]
```

Recheck permission before each protected action, including a release after
verification. A successful check alone cannot authorize publication.

## Rule 5 Feedback Loop

```mermaid
flowchart LR
    P["Pain / failure"] --> F["Finding + evidence"]
    F --> R["Root cause"]
    R --> T{"Repeated or high-risk?"}
    T -- "No" --> L["Keep local finding"]
    T -- "Yes" --> C["Smallest durable control"]
    C --> E["Enforcement + regression evidence"]
    E --> V["Field validation"]
    V --> D{"Keep / Refine / Merge / Retire"}
    D -- "Refine" --> C
```

Prefer repairing an existing rule, flow, metadata, check, test, or template
before adding a new global rule.

## Fresh Context Route

```mermaid
flowchart TD
    A["Installed tool adapter"] --> S["sdad-state.yaml\npacket, scope, validation, gates"]
    S --> X["docs/INDEX.md\nrouting map"]
    X --> C["Current source and tests"]
    C --> Q{"Current intent"}
    Q --> T["Read the targeted paths or sections once"]
    T --> B{"Large, old, generated,\nprivate, or archived?"}
    B -- "Yes" --> L["Bounded read with limits"]
    L --> W
    B -- "No" --> W["Work with current evidence"]
```

`routed_docs` is an eligible selection set. It is never a startup instruction
to read every listed file.

## Authority And Continuity

```mermaid
flowchart TD
    F{"Fact type"}
    OI["Current applicable owner instruction\ninterrupt/redirect authority"] --> F
    F -->|"Observed behavior"| E["Current source, tests, runtime,\nreproducible commands"]
    F -->|"Intended scope and acceptance criteria"| AS["state-declared active_spec\nsingle normative entrypoint"]
    F -->|"Current execution"| ST["sdad-state.yaml and active ledgers"]
    F -->|"Authorization or acceptance"| OD["One owner-decision record\nfor declared scope"]
    F -->|"Continuity"| CH["Optional current handoff\npointers only"]
    P["Unadopted/discovered SPECs, references,\narchives, filenames, dates, old/provider chat"] -. "proposal or context only" .-> F
```

`SPEC-COMPLETE.md` is an integrated baseline, not an automatic override. Owner
acceptance does not upgrade weak evidence. A new state-v2 project does not use
`save-state.md`; an existing copy is state-v1 migration input only.
Persist accepted owner redirects in SPEC/state before affected stateful work.

## One Fact, One Home

```mermaid
flowchart TD
    F{"New durable fact"}
    F -->|"Intended scope or acceptance criteria"| S["state-declared active_spec"]
    F -->|"Observed behavior"| O["Source, tests, runtime evidence"]
    F -->|"Small spec-unstated choice"| N["Implementation notes"]
    F -->|"Hard-to-reverse architecture"| A["ADR"]
    F -->|"Unresolved work"| T["TODO or finding"]
    F -->|"Authorization or acceptance"| D["Owner-decision record"]
    F -->|"Current execution"| Y["sdad-state.yaml"]
    F -->|"Cross-session links/results"| H["Current handoff"]
```

A handoff uses Authority Pointers; it does not duplicate these records.

## Three Control Axes

```mermaid
flowchart LR
    S["Scale\npersistent control surface"]
    E["Execution scope\nunit or packet"]
    G["Owner gate\nprotected-action permission"]
    V["Validation contract\nchecks and bounded claims"]
    O["Owner acceptance\nfinal human decision"]
    S --> V
    E --> V
    G --> O
    V --> O
```

Scale does not grant permission. Execution scope does not accept risk. Validation
does not imply owner acceptance.

## Guidance Through Owner Decision

```mermaid
flowchart LR
    G["Guidance\nMarkdown and adapters"] --> V["Deterministic validation\nDoctor, tests, CI"]
    V --> E["Technical enforcement\npermissions, hooks, sandbox, branch/release controls"]
    E --> O["Owner decision\nauthorization and acceptance"]
```

Each layer has a different job. Tool-native plans, sessions, checkpoints,
memory, or doctor features may be useful diagnostics, but they are not SDAD
state, handoff, Doctor, or owner authority.

## Evidence Claim Ladder

```mermaid
flowchart TD
    D["Doctor green"] --> DS["Structural consistency claim only"]
    T["Task benchmark succeeds"] --> TS["Named task claim only"]
    C["Controlled comparison succeeds"] --> CS["Improvement claim for recorded conditions"]
```

## Rendered Diagram Assets

Use these when a static or interactive visual is more useful than Mermaid:

- The [README overview](../assets/spec-driven-ai-development-infographic.png)
  shows the five steps of SPEC-Directed AI Development, the conditional owner
  gate, handoff and micro-fix fast path, progressive context with the Doctor
  router budgets, the three separate controls, the supported agent
  instruction files and the owner's acceptance decision.
- The [separate SVG diagram](../assets/spec-driven-ai-development-infographic.svg)
  shows the State v2 reading order, scale, the five-step work loop with a
  conditional owner gate, validation and owner gates.

The earlier Archify [image](../assets/sdad-control-loop.archify.png),
[interactive export](../assets/sdad-control-loop.archify.html) and
[workflow](../assets/sdad-control-loop.archify.workflow.json) document the
legacy numbered autonomy model. Use the [migration guide](autonomy-levels.md)
to interpret those labels. State v2 declares execution scope and owner gates
separately.

Rendered assets are explanatory references. They do not outrank the active
SPEC, source code, tests, current control files, or validator output.
