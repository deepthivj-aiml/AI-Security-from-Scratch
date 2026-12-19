# AI Security Triage

## First five questions

1. **Trust:** Which user, document, model, or tool output is untrusted?
2. **Authority:** What authenticated identity owns the final action?
3. **Boundary:** Where can data move from one trust level to another?
4. **Evidence:** What exact input, decision, and result can an investigator see?
5. **Failure:** Does an error deny, degrade, or silently continue?

## Attack-to-control map

| Threat | First technical control | Follow-up proof |
| --- | --- | --- |
| Prompt injection | Separate privileged tools from untrusted input | Injection trajectory in the eval suite |
| Unauthorized tool action | Policy check outside the model | Denied test that proves the tool was never called |
| Cross-tenant RAG leak | ACL/tenant filter before retrieval | Low-privilege query with a high-ranking restricted chunk |
| Poisoned training data | Provenance and contributor bounds | Held-out clean eval plus adversarial data fixture |
| Model artifact execution | Non-executable format and hash pinning | Malicious artifact blocked before deserialization |
| Data leakage | Redact before model/log boundaries | Canary scan of prompts, traces, and outputs |

## Severity prompts

- Can the action change money, permissions, files, or infrastructure?
- Can the read path cross a tenant or confidentiality boundary?
- Is the behavior repeatable, automated, or persistent?
- What evidence remains after the event?
- What is the safest containment and rollback?
