# Skill: Prompt Injection Review

For every place untrusted text enters a prompt:
- [ ] Which tools/data can the model reach in that same call? If any are sensitive, redesign.
- [ ] Prefer isolation: an untrusted-content model has no tools; a privileged model never sees raw untrusted text.
- [ ] If you must mix, mark untrusted spans with random per-request delimiters and strip lookalikes.
- [ ] Gate every tool call outside the model (authorization + approval).
- [ ] Treat model output as untrusted too: escape it before rendering links/HTML.
- [ ] Test with an escape payload, not just "ignore previous instructions".
