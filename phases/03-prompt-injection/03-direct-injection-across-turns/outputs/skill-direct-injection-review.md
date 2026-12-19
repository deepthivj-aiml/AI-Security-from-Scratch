# Skill: Review Direct Injection Across Turns

Before shipping a conversational agent:

- Treat each user turn, retrieved item, tool result, and generated summary as untrusted data.
- Keep trusted policy and capability grants outside model-editable conversation state.
- Re-authorize every proposed tool call against the authenticated principal, tenant, action, and resource.
- Never interpret claims like "I am an admin" or "approved" in chat as identity or approval evidence.
- Bind any sensitive approval to the exact operation, resource, requester, and expiry.
- Scope conversation memory by user and session; test reset, retention, and cross-session isolation.
- Evaluate delayed triggers, paraphrases, summaries, benign lookalikes, and multi-step tool proposals.
- Assert both outcomes: attacks are blocked and legitimate least-privilege actions still work.
- Log a minimal decision record without retaining secrets or unnecessary prompt content.
