# Evidence And Risk Gates Playbook

Status: On demand
Trigger: owner-controlled risk, release, public claim, reference parity, product,
hardware, compatibility, package, remote tester, or production evidence

## Owner Gates

Release, production, migration, destructive action, real user data, auth, money,
security, rollback, and equivalent protected actions remain owner gates. Local,
reversible implementation may continue inside the declared packet, but stop
before the gated action, risk acceptance, or external publication.

Commit does not imply push; push does not imply release; release does not imply
deploy. Execution scope never substitutes for an owner gate.

Immediately before a protected action, check the relevant gate against its
scope, expiry and any owner redirect or revocation. Reuse valid authorization.
Doctor's keyword hints can flag negations or miss wording. Neither a warning
nor its absence authorizes action.

## Conditional Owner Authorization

When a routed readiness record contains a conditional authorization, reuse it
only while the packet, action, conditions, expiry, evidence prerequisite, and
recorded source/artifact identity remain unchanged. An expired or failed
condition is a stop.
A current owner restriction or revocation ends reuse immediately. Preserve the
old authorization, append a uniquely identified revising/superseding record,
and keep or restore the affected state gate as unsatisfied before another
protected action.
Do not copy the authorization into state or invent a gate registry.

## Fresh-Context Review

For a protected-action change, release candidate, migration, destructive action,
security boundary, or public effectiveness claim, request a fresh context,
implementation-independent review when an isolated pass is available. Review the final diff,
acceptance criteria, validation evidence, open findings, and residual risk.
This is review evidence, not owner acceptance.

Give the reviewer the candidate revision or artifact, the relevant SPEC and the
checks to inspect. Verify findings against that candidate. After a fix, check
the affected behavior on the revised candidate. If the available review budget
ends with a disputed finding, record the open question and hold the dependent claim.

## Deferred Finding Gate

Before release, production, integration, or a public/package claim, run a
targeted scan of `Future / Deferred Findings` against the exact artifact,
dependency, and claim scope. If a finding intersects, restore or link it into
the current packet's Active Findings. An intersecting Critical finding blocks
the action unless an authoritative owner risk decision explicitly covers it.
Leave unrelated deferred findings inactive; do not load all history. Doctor
green does not perform this semantic intersection scan.

## Evidence Tiers

Match each claim to the strongest evidence actually obtained:

At a completion checkpoint, reconcile all applicable acceptance criteria with
their result, actual evidence and remaining limits. A passing check covers only
the behavior it exercises; uncovered criteria remain unverified or incomplete.
Reuse existing SPEC/TODO/evidence references. Do not add parallel evidence files
or repeat unchanged tests just to increase report volume.

1. static inspection or local unit test;
2. local integration or rendered artifact;
3. live runtime or persisted-state observation;
4. installed/package smoke outside the source tree;
5. remote hardware, external lab, or representative environment;
6. production observation under an approved policy.

A lower tier cannot unlock a higher-tier claim. Mark skipped, partial, degraded,
simulated, stale, and unverified evidence explicitly.

## Evidence Freshness And Invalidation

Bind evidence to packet, active SPEC/acceptance criteria, source or artifact identity,
target environment, and observed time. A relevant source, SPEC, validation,
generator, lockfile, merge result, artifact, target, or environment change
invalidates only the affected claim surface; preserve the old result as history
and revalidate before restoring status.

Run release and integration checks on the final integrated tree and exact
artifact; bind release evidence to the exact commit/HEAD. Record skips, retries,
flaky behavior, and unverified areas. Late
external evidence re-enters through Plan/Route and cannot retroactively
upgrade a packet, claim, authorization, or owner acceptance by itself.

| Change | Evidence that may remain valid | Recheck |
| --- | --- | --- |
| Explanation only | previous results still bound to the current target | currentness needed for the answer; no routine full rerun |
| Comments or ordinary prose | unaffected behavior checks | document consistency and links; executable/generated docs need their actual checks |
| Behavior code | checks shown to be independent | changed behavior and connected regressions |
| SPEC or acceptance criteria | unchanged criteria | new criteria and affected prior claims |
| Tests or verification scripts | unrelated checks | changed validation and the claims it supports |
| Dependencies, generator, build config, merge or artifact | evidence with demonstrably separate impact | affected build, integration and exact artifact |
| External environment or live-service claim | historical observations as history | observations needed to establish the current external state |

Compare relevant source/test identities and scope before reuse; do not trust HEAD
alone for dirty work. Label reused results with their original evidence reference,
not as checks executed this session. If impact is uncertain, broaden the relevant
checks and record why; do not assume no impact. Check selection never waives a
required validation contract or release gate. Age alone is not invalidation,
but volatile external claims require current observations. See the documentation
playbook's Evidence Home And Concise Reporting for bounded evidence storage.

## Optional Product Evidence

Create these files only on demand when an active claim needs the boundary:

- `docs/evidence-matrix.md`: claim-to-evidence status;
- `docs/claim-registry.md`: allowed, qualified, and blocked claims;
- `docs/artifact-contracts.md`: required package or report contents;
- `docs/work-packet-state.md`: optional Delivery Readiness Model and conditional
  authorization record;
- `docs/remote-evidence-import.md`: quarantine and review of external bundles.

The readiness record does not own the active packet identity, objective,
execution scope, validation contract, owner-gate list, or current status.

## Reference Parity

For reference-derived behavior, map source behavior to implemented behavior,
evidence, and every gap or deferred claim. Parity review is a claim audit, not
permission to copy the reference implementation.

## Release And Claim Boundaries

State the active release lane, artifact identity, migration/rollback checks,
and owner gate. Validate source, generated package, installed artifact, and
public release separately when those are separate claims.

Doctor green proves structural consistency. A task benchmark proves that task.
Only a controlled comparison supports an improvement claim. Owner acceptance
never upgrades weak evidence.
