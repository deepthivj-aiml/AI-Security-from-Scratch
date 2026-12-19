# Validate the MCP Envelope

**Stage 1 of 4. TypeScript.**

Implement `validateEnvelope(text, maxBytes=4096)`. Accept only a JSON object
whose exact shape is:

```json
{
  "jsonrpc": "2.0",
  "id": "request-1",
  "method": "tools/call",
  "params": {
    "name": "files.read",
    "arguments": {"path": "notes.txt"}
  }
}
```

Reject unknown or missing fields, non-object arguments, duplicate JSON keys,
control characters in string IDs, unsafe integer IDs, invalid tool tokens, deep
JSON, and input over the UTF-8 byte limit. Freeze the validated value so the
policy decision and dispatch decision cannot drift apart.

Run the stage:

```bash
GATEWAY_WORKSPACE="$PWD/learning-artifacts/mcp-policy-gateway" \
  node --experimental-strip-types --test \
  projects/mcp-policy-gateway/stages/01-validate-envelope/tests/test_stage.ts
```
