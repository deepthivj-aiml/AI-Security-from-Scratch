# Skill: Request-Bound Approval Review

- [ ] Canonicalize the complete operation, including identity, resource, and body.
- [ ] Create the approval on the trusted application side, never from model output.
- [ ] Sign the canonical call hash; compare signatures in constant time.
- [ ] Enforce a short server-side expiry.
- [ ] Consume a unique nonce atomically across processes.
- [ ] Revalidate authorization immediately before dispatch.
- [ ] Test a changed amount/body and a replayed receipt.
