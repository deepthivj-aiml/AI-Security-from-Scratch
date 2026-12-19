# Compose the Secure Retrieval Gateway

**Stage 4 of 4. Python.**

Implement `secure_gateway`. It must return a `GatewayResult` containing ranked
chunks and one valid citation for each chunk.

Authorization, quarantine, and source integrity are all evaluated before the
rank function receives a candidate. Reuse `retrieve`; do not reintroduce a
post-filter path that ranks denied or untrusted content.

```bash
python3 scripts/project_test.py secure-rag-gateway --all --path learning-artifacts/secure-rag-gateway --strict
```

The final grader runs all four cumulative stages and verifies that every
emitted citation validates against the returned result.
