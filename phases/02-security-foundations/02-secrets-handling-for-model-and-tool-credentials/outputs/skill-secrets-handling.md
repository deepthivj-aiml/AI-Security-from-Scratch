# Skill: AI Credential Handling

- [ ] Keep provider and tool credentials out of source, prompts, model output, and general-purpose logs.
- [ ] Store credentials in a managed secret service and grant access to trusted workload identities.
- [ ] Give each workload a separate, least-privilege credential; deny unknown scopes.
- [ ] Fail closed when a required credential is missing or blank; never use a real-looking default.
- [ ] Log credential identifiers and access outcomes, never credential values or raw authorization headers.
- [ ] Prefer short-lived credentials and maintain a tested rotation and revocation path.
- [ ] Treat environment variables as delivery, not secure storage; check inheritance and diagnostic exposure.
