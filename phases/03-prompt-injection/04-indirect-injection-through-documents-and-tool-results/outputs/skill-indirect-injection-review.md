# Skill: Reviewing Indirect Injection Boundaries

Use this checklist when a model consumes documents, retrieval results, browser
content, or tool output.

## Trace provenance

- [ ] Record source ID, source type, tenant, and retrieval context separately
      from the text.
- [ ] Preserve provenance through chunking, summaries, caches, and hand-offs.
- [ ] Confirm the source was authorized for this principal before retrieval.
- [ ] Treat tool responses as untrusted when their payload can contain
      user-controlled or third-party text.

## Bound capability

- [ ] Derive per-task tool availability from server-side policy.
- [ ] Re-authorize tool, action, arguments, resource, and recipient at execution.
- [ ] Keep read-only analysis separate from sensitive write capabilities.
- [ ] Require independent approval bound to the exact operation when needed.

## Test and observe

- [ ] Include poisoned and benign fixtures for every content channel.
- [ ] Assert blocked proposals create no side effect.
- [ ] Assert legitimate low-risk tasks still complete.
- [ ] Log policy decisions and source identifiers without copying full content.
- [ ] Track attack success and benign task completion across regression runs.

Delimiters and data marking improve clarity, but must not be the authorization
boundary.
