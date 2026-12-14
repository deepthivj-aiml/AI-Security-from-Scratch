# Skill: Agent Tool Authorization Review

- [ ] Tool allowlist per agent; unknown tools/actions denied.
- [ ] Permissions come from the authenticated user, not the model.
- [ ] Destructive/external actions require human approval from the UI, bound to the exact call.
- [ ] Model output is parsed strictly; malformed → deny.
- [ ] Every decision (allow and deny) is logged with user, call, reason.
- [ ] Resource scoping: the user can only touch their own records.
- [ ] Tests include an injected `"approved": true` and an unknown tool.
