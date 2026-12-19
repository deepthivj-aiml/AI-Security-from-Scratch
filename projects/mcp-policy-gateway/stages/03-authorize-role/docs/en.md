# Authorize Exact Tool Roles

**Stage 3 of 4. TypeScript.**

Implement `authorize(envelope, identity, policy)`. Accept only envelopes and
identities produced by the previous stages. Look up the exact tool as an own
policy key, require a well-formed role array, and allow access only when a
trusted identity role matches exactly.

There are no wildcard tools, wildcard roles, inherited policy entries, or
implicit administrator roles. Invalid or unmatched inputs return a decision
with `allowed: false`.

Run the stage:

```bash
GATEWAY_WORKSPACE="$PWD/learning-artifacts/mcp-policy-gateway" \
  node --experimental-strip-types --test \
  projects/mcp-policy-gateway/stages/03-authorize-role/tests/test_stage.ts
```
