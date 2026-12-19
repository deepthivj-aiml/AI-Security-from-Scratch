# Skill: AI Identity and Session Boundaries

- [ ] Authenticate every request and derive the principal from a trusted identity provider.
- [ ] Never trust a client- or model-supplied user ID as authenticated identity.
- [ ] Bind each conversation session to its owner and tenant; check ownership on every read and write.
- [ ] Treat opaque session handles as bearer secrets: use high entropy and keep them out of URLs and logs.
- [ ] Enforce expiration and revocation; return safe errors that do not disclose session existence.
- [ ] Keep authentication, session ownership, data authorization, and tool authorization as distinct checks.
- [ ] Use secure cookie and CSRF controls when browser cookies carry session credentials.
