# Evaluate a Deny-by-Default Policy

**Stage 2 of 4. Python.**

Implement `authorize` against trusted permissions. Reject unknown tools and
actions, then require `tool:action` permission. Sensitive actions require an
approval; the learner cannot satisfy that requirement with a flag embedded in
the call.

```bash
python3 scripts/project_test.py tool-call-firewall --stage 2 --path learning-artifacts/tool-call-firewall
```

The grader reruns Stage 1. A denied decision must be testable without invoking
the underlying tool.
