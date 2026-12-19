# Create Trusted Identities

**Stage 2 of 4. TypeScript.**

Implement `createTrustedIdentity(subject, roles)`. It is the only supported
way to create an identity accepted by the later authorization stage. Restrict
subjects and roles to bounded tokens, cap the role set, remove no data
silently, and reject duplicates. Freeze the identity and copied role array.

The MCP envelope deliberately has no subject or role fields. In a real
service, an authentication middleware verifies credentials and creates this
object from its trusted result. Request JSON must never call this function.

Run the stage:

```bash
GATEWAY_WORKSPACE="$PWD/learning-artifacts/mcp-policy-gateway" \
  node --experimental-strip-types --test \
  projects/mcp-policy-gateway/stages/02-trust-identity/tests/test_stage.ts
```
