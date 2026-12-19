# Skill: AI Workflow Authorization

- [ ] Derive principal roles and attributes from trusted authentication, never from model output or request payloads.
- [ ] Use explicit, deny-by-default action/resource rules; reject unknown actions and resource kinds.
- [ ] Enforce tenant boundaries for every read and write.
- [ ] Combine role grants with resource attributes and ownership/delegation relationships where required.
- [ ] Resolve resource attributes server-side and reauthorize immediately before sensitive operations.
- [ ] Bind each policy decision to the exact principal, action, and resource; never reuse an allow for a changed request.
- [ ] Apply authorization before retrieval enters model context and before a tool performs a side effect.
- [ ] Keep policy reasons useful for audit while avoiding prompts, secrets, and unnecessary resource data in logs.
- [ ] Require request-bound approval and transaction safeguards for high-impact writes.
