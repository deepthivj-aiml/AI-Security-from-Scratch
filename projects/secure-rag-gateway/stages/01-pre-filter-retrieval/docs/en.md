# Pre-filter Tenant and ACL Candidates

**Stage 1 of 4. Python.**

Implement `pre_filter` and the candidate selection portion of `retrieve`.
A requester must have the same tenant ID and at least one principal explicitly
present in the chunk ACL. Empty ACLs deny access; a wildcard is not supported.

Filtering must happen before `rank` is called and before `limit` is applied.
Pass only candidate chunks to the rank function, so a post-filter implementation
cannot leak unauthorized data through ranking behavior.

```bash
python3 scripts/project_test.py secure-rag-gateway --stage 1 --path learning-artifacts/secure-rag-gateway
```

The grader verifies exact tenant matching, ACL denial, and ordering. Later
stages will add quarantine and integrity checks to the same pre-ranked path.
