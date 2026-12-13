# Open Implementation Items

Status: Active
Scope: Current implementation backlog only

## Current Priority

1. Keep review findings current.
2. Finish the smallest useful active SPEC slice.
3. Move resolved TODOs and their evidence to Recently Closed. Keep unresolved criteria visible.
4. Keep release or production-readiness gates explicit when applicable.

## Active Work

- [ ] [packet:bootstrap] Define the first active SPEC slice, evidence, and completion condition.

When parallel lanes or material decision-impact review triggers the coordination
profile, keep the parent/integration item visible and use
`sdad/playbooks/coordination-and-decision-trace.md`. A lane label never replaces
packet identity. Only a completed lane with all required evidence satisfies a
dependency; every other terminal result requires explicit disposition.

## Future / Deferred

- Record ideas here only when they are not active implementation work yet.
- Agent discovery does not activate scope. Link a duplicate, route an active
  defect to findings, or keep an out-of-scope improvement here as a candidate
  with its activation authority and revisit trigger.
- Moving active work here requires the original packet, defer reason, and an
  explicit revisit trigger. Reclassification is not completion evidence.
- If this file becomes a long journal, move old material to archive/history and
  keep this file focused on current active work.

## Release / Production Readiness

- [ ] [packet:bootstrap] Define release or production evidence when this project will ship or deploy.

## Recently Closed

- Move a record here only with a resolution kind plus bounded completion
  evidence, an authoritative owner resolution/acceptance decision, or a named
  superseding packet with a reciprocal active-item link.
  Moving the text is not itself closure.
- Archive older closed history when it no longer affects current decisions.
