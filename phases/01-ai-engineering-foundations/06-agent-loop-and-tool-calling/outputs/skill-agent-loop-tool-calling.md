# Skill: Secure Agent Loop and Tool Calling

Registry:
1. Every tool declares name, description, JSON schema (`required`, types, `enum`, bounds, `additionalProperties: false`), a side-effect flag, and a cost.
2. Treat tool descriptions and tool results as untrusted model input: anything a third party can write can steer the next call.

Each model turn, in the loop (never in the prompt):
3. Parse strictly: exactly `{"tool", "args"}` or `{"final"}`; on invalid JSON, unknown tool, or bad shape, execute nothing and return an ERROR observation.
4. Reject unknown tools (default deny).
5. Enforce a per-task tool allowlist; read-only tasks get read-only tools.
6. Validate args against the schema; reject extra, missing, mistyped, and out-of-enum values.
7. Require human approval for side-effecting tools; show the approver the exact tool and args, not a model summary.
8. Apply business rules the schema cannot express (refund ≤ order total, email only the record owner).
9. Catch tool exceptions; a crash becomes an observation, not a dead loop.

Budgets and evidence:
10. Enforce independent max_steps and max_cost (plus wall-clock / per-tool limits in production).
11. Log every model turn: step, raw output, tool, args, decision, observation. Alert on blocked or denied write attempts.
12. Test each control with a case that fails when that control alone is removed (not just the end outcome).
