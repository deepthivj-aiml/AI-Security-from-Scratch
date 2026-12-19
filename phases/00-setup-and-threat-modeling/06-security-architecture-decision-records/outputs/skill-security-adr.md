# Skill: Security ADR

Template:

```markdown
# ADR-NNNN: <decision in one line>

- Status: Proposed | Accepted | Deprecated | Superseded
- Date: YYYY-MM-DD
- Deciders: <teams>
- Threats: <threat-model / finding / requirement IDs>
- Controls: <what is built>
- Verification: <repo/path/test_file.py::test_name>   (risk acceptance only: manual: <process>)
- Supersedes / Superseded-By: ADR-NNNN (both sides)
- Review-By: YYYY-MM-DD
- Type: risk-acceptance + Risk-Owner: <person> + Expires: YYYY-MM-DD   (when accepting risk)

## Context
## Decision
## Consequences
## Alternatives Considered
```

Rules: threat IDs must exist; verification test must exist and fail if the control is removed; never edit an accepted decision, supersede it; risk acceptances expire and fail CI after expiry; list threats with no accepted decision.
