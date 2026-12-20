# Skill: Agent Action Evidence Review

Use this checklist to assess whether agent tool actions can be investigated
without retaining unnecessary sensitive content.

## Event quality

- [ ] Link each decision to an authenticated principal, tenant, request, and
  stable resource identifier.
- [ ] Record tool/action, policy decision and version, outcome, and opaque
  approval receipt ID.
- [ ] Preserve event sequence and trusted timestamp source.
- [ ] Exclude raw prompts, secrets, full arguments, and tool response bodies by
  default.

## Limits and integrity

- [ ] Bound field sizes, event volume, retention, and export.
- [ ] Validate a fixed schema and reject unexpected fields.
- [ ] Detect modification, removal, reordering, and sequence gaps.
- [ ] Anchor signatures or chain heads outside the log's write trust domain.

## Operations and privacy

- [ ] Restrict read, write, export, and deletion permissions.
- [ ] Define retention and privacy-preserving deletion behavior.
- [ ] Alert on missing evidence, policy changes, and integrity failures.
- [ ] Test the authorization decision independently from audit-chain validity.

A valid chain only shows that the included records are internally consistent
relative to a trusted anchor; it does not prove that the original decision was
correct or that omitted events never happened.
