# Quarantine Poisoned Chunks

**Stage 2 of 4. Python.**

Implement `quarantine_reason` and integrate it into `retrieve`. Check explicit
quarantine metadata, normalize blocked-phrase comparisons, and detect every
configured canary. Neither a blocked instruction nor a canary may reach the
rank function.

Use Unicode NFKC normalization plus case folding so visually and case-variant
rules are compared consistently. Return a short reason for a quarantine
decision and `None` for a clean chunk.

```bash
python3 scripts/project_test.py secure-rag-gateway --stage 2 --path learning-artifacts/secure-rag-gateway
```

The grader reruns Stage 1 and verifies that quarantine happens before ranking.
Production applications should manage these rules and source canaries outside
model-controlled content.
