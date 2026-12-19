# Skill: Authorization and Abuse-Case Requirements

1. Write each rule as data: ID, statement, subject, action, resource, context, expected decision, abuse class.
2. Default deny; unknown roles and actions are denied.
3. For every permitted (role, action): at least one allow and one deny case.
4. Always cover: bola, cross-tenant, limit-bypass, confused-deputy, missing-delegation, approval-replay, self-approval, unknown-action.
5. AI agents: require on_behalf_of; effective rights = agent ∩ user; check the user before any approval.
6. Approvals bind actor, user, action, object, tenant, and amount; approver ≠ requester.
7. Enforce in the data-owning service; log the denial reason; run the requirement suite and coverage check in CI.
