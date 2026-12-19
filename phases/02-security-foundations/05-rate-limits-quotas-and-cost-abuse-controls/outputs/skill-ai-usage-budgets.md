# Skill: AI Usage Budgets and Abuse Controls

- [ ] Derive principal and tenant scope from verified server-side identity; do not accept budget scope from model output.
- [ ] Apply layered limits: burst/sustained rate, concurrency, per-run steps and fan-out, per-user budget, tenant budget, and provider ceiling.
- [ ] Use weighted request units where cost varies; configure both bucket capacity and refill rate.
- [ ] Atomically reserve a conservative estimate before billable provider or tool work; include all outstanding reservations in admission.
- [ ] Reconcile the reservation against measured actual usage on success, failure, timeout, cancellation, and recovery.
- [ ] Record actual overruns instead of clamping them to estimates; constrain subsequent work and alert on estimate drift.
- [ ] Use shared atomic state across replicas; define reservation deadlines, idempotency, crash recovery, and provider reconciliation.
- [ ] Bound model output, retries, parallel fan-out, tool calls, elapsed time, and total agent-run spend.
- [ ] Apply backpressure, fair scheduling, and bounded retry behavior; never retry overload in a tight loop.
- [ ] Monitor usage and denials by safe scope without logging prompts, secrets, or unnecessary personal data.
- [ ] Test simultaneous admissions, boundary values, weighted requests, provider failures, streamed cancellation, and multi-replica behavior.
