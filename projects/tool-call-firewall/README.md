# Tool Call Firewall

Authorize exact AI tool operations before they cross a side-effect boundary.

Build the project in four cumulative stages:

1. Validate the JSON call envelope.
2. Evaluate deny-by-default user policy.
3. Sign, verify, expire, and consume one exact approval.
4. Produce a bounded audit record.

## Start

```bash
python3 scripts/project_test.py tool-call-firewall --init learning-artifacts/tool-call-firewall
python3 scripts/project_test.py tool-call-firewall --stage 1 --path learning-artifacts/tool-call-firewall
```

The first run intentionally reports that Stage 1 is not implemented. Implement
`firewall.py`, rerun the grader, and continue one stage at a time. Earlier
tests continue to run in later stages.

```bash
python3 scripts/project_test.py tool-call-firewall --all --path learning-artifacts/tool-call-firewall
python3 scripts/project_test.py tool-call-firewall --all --solution --strict
```

## Boundary

The learner supplies application code; Python provides no network or OS
sandbox. In production, place this gate before a real tool dispatcher, use a
trusted identity provider, and store consumed approval nonces atomically in
shared durable state.
