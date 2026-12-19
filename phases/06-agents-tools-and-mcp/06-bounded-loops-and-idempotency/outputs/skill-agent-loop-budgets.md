# Skill: Agent Loop and Idempotency Review

- [ ] Set step, wall-clock, retry, tool, token, and cost budgets.
- [ ] Check budgets before side effects and before returning duplicates.
- [ ] Derive an idempotency key from authenticated identity and exact operation.
- [ ] Atomically persist operation/result state across processes.
- [ ] Report a bounded termination reason and audit the final state.
- [ ] Test a repeated side effect and a loop that exhausts one budget.
