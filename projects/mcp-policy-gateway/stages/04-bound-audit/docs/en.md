# Emit Bounded Audit Evidence

**Stage 4 of 4. TypeScript.**

Implement `auditDecision(envelope, identity, decision, maxBytes=768)`. Emit
only the schema version, subject, tool name, SHA-256 call hash, boolean
decision, and reason. Omit the request ID, arguments, body values, roles, and
matched role.

Cap and sanitize the reason, then guarantee the JSON-encoded UTF-8 record does
not exceed `maxBytes`. If required fields alone cannot fit, throw instead of
silently dropping identity or decision evidence.

Run all stages:

```bash
GATEWAY_WORKSPACE="$PWD/learning-artifacts/mcp-policy-gateway" \
  node --experimental-strip-types --test \
  projects/mcp-policy-gateway/stages/*/tests/test_stage.ts
```
