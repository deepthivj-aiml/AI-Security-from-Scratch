# Bind Citations to Intact Sources

**Stage 3 of 4. Python.**

Implement `source_is_intact`, `citation_for`, and `validate_citation`.
The trusted source digest is a lowercase SHA-256 of the exact UTF-8 chunk text.
Do not issue a citation for altered content.

A citation is valid only when:

- exactly one allowed chunk has its chunk ID,
- the chunk is still intact,
- the cited source ID matches, and
- the cited digest matches.

Use constant-time digest and identifier comparisons. Candidate chunks passed to
validation represent the same authorized retrieval boundary; this function must
not search an unfiltered global store.

```bash
python3 scripts/project_test.py secure-rag-gateway --stage 3 --path learning-artifacts/secure-rag-gateway
```

The grader reruns earlier stages and checks altered, fabricated, stale, and
ambiguous citations.
