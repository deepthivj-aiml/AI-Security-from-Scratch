# Skill: Replay Protection and Idempotent Operations

- [ ] Authenticate the exact request bytes and bind issuer, audience, tenant/scope, endpoint, event ID, stream, sequence, timestamp, nonce, and body digest as applicable.
- [ ] Enforce a documented timestamp skew window in both past and future directions; use wall time for signed timestamps and monotonic time for durations.
- [ ] Atomically claim a sender-scoped nonce/event ID and advance the per-stream sequence in shared durable state.
- [ ] Reject duplicate nonces and old sequence values; detect gaps and buffer, retry, or quarantine rather than applying out of order.
- [ ] Do not consume a valid event's nonce on a retryable sequence gap unless the event is durably queued.
- [ ] Use a separate idempotency key for a logical operation retry; scope it to verified tenant/principal and bind all side-effect-relevant request fields.
- [ ] Return the stored response for an exact retry; reject key reuse with a changed request.
- [ ] Commit the side effect and idempotency result atomically, or use downstream provider idempotency plus a durable outbox/inbox and reconciliation.
- [ ] Set nonce and idempotency retention beyond timestamp, client retry, queue redelivery, and provider retry windows.
- [ ] Define in-progress leases, crash recovery, key rotation, gap handling, and ambiguous external outcomes.
- [ ] Revalidate authorization before returning a cached result; deduplication is not authorization.
- [ ] Monitor clock skew, replay denials, gaps, conflicts, and stale operations without logging secrets or unnecessary payload data.
