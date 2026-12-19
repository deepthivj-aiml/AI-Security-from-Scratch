# Tool Call Firewall

## The Problem
An agent's tool call is model output, and model output can be steered by any document, email or web page the model reads (Phase 03). If your app runs whatever the model proposes, the attacker controls your tools.

**Model output is a proposal, not permission.**

## The Concept

The model selects a proposed operation, while the application supplies the
authenticated user, policy, tool allowlist, and approval state. A deterministic
gate must decide before the tool receives anything.

## Build It
`code/main.py` puts a deterministic gate between the model and the tools:
- **Default deny**: unknown tools and actions are rejected.
- **Least privilege**: the *user's* permissions decide, not the model's.
- **Human approval** for write/delete. The `approved` flag comes from your UI and is ignored if it appears in model output.
- **Fail closed**: malformed output is rejected.
- **Audit**: every allow and deny decision is recorded.

```bash
python3 code/main.py
```

## Prove It
```bash
cd code && python3 -m unittest discover -s tests
```
The tests show that authorized reads work, that unauthorized writes never reach the tool even when approved, and that the model can't approve its own call. Unknown tools and actions and malformed output are denied, and every decision is logged.

## Use It
MCP clients, agent SDKs and cloud agent platforms use the same pattern: tool allowlists, scoped OAuth tokens per user, confirmation prompts for destructive actions, and audit logs. Lesson 05/02 binds approvals to the exact request so an approved call can't be swapped or replayed.

## Exercises

1. Add per-resource ownership to the policy result.
2. Add a user-controlled tool and a denied tool.
3. Require an audit record for every malformed and denied call.

## What This Does Not Protect
- Permitted actions used for harm, such as reading allowed data and then leaking it in the reply.
- Humans who approve every prompt without reading it.
- Resource-level scope. Real systems also check *which* file, customer or account.
- Bugs inside the tools themselves.
