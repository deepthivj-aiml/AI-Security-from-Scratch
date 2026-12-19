# Skill: Cross-Agent Delegation Review

- [ ] Preserve the original user and tenant through every hop.
- [ ] Derive child scopes by intersection, never union or lookup by agent name.
- [ ] Bind delegation to the intended receiving agent and hop.
- [ ] Enforce expiry, hop, cost, and tool-count budgets.
- [ ] Revalidate resource authorization at the final tool boundary.
- [ ] Record the chain; never place parent credentials in the message.
