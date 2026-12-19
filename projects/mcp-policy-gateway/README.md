# MCP Policy Gateway

Build a fail-closed boundary before an MCP tool dispatcher. The four stages add:

1. Exact `tools/call` envelope validation.
2. Immutable identities sourced outside the model request.
3. Exact tool-to-role authorization.
4. Byte-bounded audit output without raw arguments.

## Start

Copy the starter, then run each stage's tests from the repository root:

```bash
mkdir -p learning-artifacts
cp -R projects/mcp-policy-gateway/starter learning-artifacts/mcp-policy-gateway
GATEWAY_WORKSPACE="$PWD/learning-artifacts/mcp-policy-gateway" \
  node --experimental-strip-types --test \
  projects/mcp-policy-gateway/stages/01-validate-envelope/tests/test_stage.ts
```

Continue with stage 2, and combine completed stage selectors as needed. Run the
reference implementation through every stage with:

```bash
GATEWAY_WORKSPACE="$PWD/projects/mcp-policy-gateway/solution" \
  node --experimental-strip-types --test \
  projects/mcp-policy-gateway/stages/*/tests/test_stage.ts
```

Node 22.6 or newer is required for built-in TypeScript type stripping. No
packages are needed.

## Boundary

The gateway validates and authorizes data; it does not provide an MCP server or
authenticate users. Call `createTrustedIdentity` only from an already
authenticated server-side adapter, never from request JSON. Put the returned
decision and the original immutable envelope on the same dispatch path.
