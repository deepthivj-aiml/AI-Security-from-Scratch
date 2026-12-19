# Secure RAG Gateway

Build a retrieval boundary that prevents cross-tenant results, quarantines
poisoned chunks, and emits citations bound to intact source content.

Build the project in four cumulative stages:

1. Pre-filter tenant and ACL candidates before ranking.
2. Detect poisoned instructions and canary leakage.
3. Verify source digests and citations.
4. Compose a fail-closed retrieval result.

## Start

```bash
python3 scripts/project_test.py secure-rag-gateway --init learning-artifacts/secure-rag-gateway
python3 scripts/project_test.py secure-rag-gateway --stage 1 --path learning-artifacts/secure-rag-gateway
```

Implement `gateway.py`, rerun the grader, and continue one stage at a time.
Earlier stage tests continue to run in later stages.

```bash
python3 scripts/project_test.py secure-rag-gateway --all --path learning-artifacts/secure-rag-gateway --strict
python3 scripts/project_test.py secure-rag-gateway --all --solution --strict
```

## Boundary

This project models trusted identity, ACL, and policy metadata passed by the
application. It is not a vector database or a sandbox. In production, keep the
filter predicates in the storage query, protect metadata updates, rotate
canaries, and retain authoritative source hashes.
