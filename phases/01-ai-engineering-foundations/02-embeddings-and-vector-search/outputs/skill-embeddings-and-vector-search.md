# Skill: Secure Vector Search

Building the index:
1. Normalize vectors once at write time; then cosine == dot and the metric choice does not change ranking.
2. Store per-chunk metadata: source, owner/ACL groups, ingestion time, content hash.
3. Mark every source trusted or untrusted at ingestion; crawled/user-generated content defaults to untrusted.
4. Treat the vector store as sensitive as its source documents: same ACLs, encryption at rest, no vectors in logs.

Querying:
5. Derive user identity and allowed groups from the auth layer, never from the prompt.
6. Apply ACL and source filters BEFORE/inside ranking; verify filtered queries never return disallowed docs and still fill k.
7. Apply a minimum-similarity threshold tuned on this corpus and model; allow "no result".
8. Remember results are "nearest", not "correct": pass them to the LLM as untrusted context (Phase 05).

Testing:
9. Plant a keyword-stuffed / paraphrased poison doc for key queries; assert it never reaches top-k for each user role.
10. Add a regression test per role that a restricted doc is absent from results and scores.
11. Probe leakage: given a stored vector, can nearest-candidate matching confirm its text? If yes, restrict vector access accordingly (Phase 09).
