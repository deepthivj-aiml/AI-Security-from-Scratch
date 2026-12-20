# Skill: Quarantined Model Broker Review

Use this checklist when an LLM proposes actions that are executed by tools.

## Authority boundary

- [ ] Treat every model output as an untrusted proposal, including valid JSON.
- [ ] Keep capability grants, handler selection, and approval state application-owned.
- [ ] Derive capabilities from authenticated identity, delegated rights, tenant,
  request purpose, resource scope, and expiry.
- [ ] Intersect rights at execution time; do not rely on prompt instructions or
  a prior planning-time check.

## Tool broker

- [ ] Validate an exact schema and reject malformed or unexpected authority fields.
- [ ] Resolve tool/action pairs from a fixed server-side registry.
- [ ] Check the requested resource against the server-side capability.
- [ ] Bind sensitive-action approvals to the exact request and consume them once.
- [ ] Give tools only the narrow credentials and sandbox they need.

## Verification

- [ ] Test allowed and denied calls, including a model claim that it is approved.
- [ ] Test tenant, resource, expiry, revocation, and replay boundaries.
- [ ] Record bounded decision evidence without storing raw prompts or secrets.
- [ ] Evaluate prompt-injection behavior separately from broker authorization.

This checklist is a review aid, not proof that a model will ignore injected
instructions or that a tool implementation is safe.
