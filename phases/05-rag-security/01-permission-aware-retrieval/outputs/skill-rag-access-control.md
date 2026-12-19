# Skill: RAG Access Control Review

- [ ] Every chunk carries ACL/tenant metadata from the source system.
- [ ] Filter by the authenticated user's groups *inside* the retrieval query (pre-filter).
- [ ] User identity comes from the session, never from model output or the prompt.
- [ ] Derived artifacts (summaries, caches, embeddings) inherit source ACLs.
- [ ] Permission changes propagate to the index within a defined SLA.
- [ ] Test: a low-privilege user's best-matching query must not return restricted chunks.
