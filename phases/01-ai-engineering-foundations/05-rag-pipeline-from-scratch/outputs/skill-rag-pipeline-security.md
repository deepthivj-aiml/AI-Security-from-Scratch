# Skill: RAG Pipeline Security Review

Ingest:
1. Every chunk stores `id#index`, `source`, and an authorization label (tenant/ACL) copied from the source system, not inferred.
2. Chunk on sentence/token boundaries with overlap; record where untrusted sources (wiki, tickets, web, email) enter the index.

Retrieve:
3. Tenant/ACL comes from the authenticated session, never from the request body or the model.
4. Apply the filter BEFORE ranking (inside the vector search), not to the returned top-k.
5. Test: a query that matches another tenant's document returns no foreign chunk and still fills k from allowed chunks.

Assemble:
6. Retrieved text goes in explicit data blocks with a system rule that data is not instructions; datamark it.
7. Escape (or nonce) the delimiters so a chunk cannot close its own block; assert block count == chunk count.
8. Keep secrets out of the prompt entirely; a system-prompt "never reveal" is not a control.

Generate and verify:
9. Every citation must be in the set retrieved for THIS request; quoted spans must be substrings of the cited chunk.
10. Reject or flag uncited answers; treat verification as integrity, not authorization or truth.

Test with oracles:
11. Canary in the system prompt, a poisoned doc with an injection, a delimiter-breakout doc, a cross-tenant query, and fabricated / real-but-unretrieved citations.
12. Remember spotlighting lowers, not removes, injection success on real models; measure rates (Phase 03) and handle poisoning (Phase 05/07).
