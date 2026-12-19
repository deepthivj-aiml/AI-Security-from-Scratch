# Secure Agent Capstone

Build and assess one complete agent request. The stages enforce strict ingress,
permission-aware retrieval, exact tool approval, durable idempotency, and
redacted audit evidence as one trajectory.

```bash
python3 scripts/project_test.py secure-agent-capstone --init learning-artifacts/secure-agent-capstone
python3 scripts/project_test.py secure-agent-capstone --stage 1 --path learning-artifacts/secure-agent-capstone
python3 scripts/project_test.py secure-agent-capstone --all --path learning-artifacts/secure-agent-capstone --strict
```

The project uses SQLite so approvals and idempotency survive across processes.
The actual tool is a synthetic callable. The grader verifies that a denied
trajectory never invokes it and that a repeated operation returns the same
result without a second side effect.

Use `--container` to run learner code in a read-only, no-network container
when Docker is available.
