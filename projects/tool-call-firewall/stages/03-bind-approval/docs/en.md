# Bind and Consume an Approval

**Stage 3 of 4. Python.**

Implement `issue_approval` and the approval branch of `authorize`. The receipt
must bind a canonical call hash, include an application-owned expiry and nonce,
and use HMAC. Verification rejects changed bodies, altered signatures, expiry,
and replay.

```bash
python3 scripts/project_test.py tool-call-firewall --stage 3 --path learning-artifacts/tool-call-firewall
```

The set of consumed nonces is in memory for this lesson. A production system
must use concurrency-safe durable state.
