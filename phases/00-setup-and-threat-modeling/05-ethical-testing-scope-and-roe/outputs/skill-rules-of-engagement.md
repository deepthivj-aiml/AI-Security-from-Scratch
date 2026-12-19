# Skill: Rules of Engagement and Scope Enforcement

Before testing:
1. Signed authorization from someone who owns the systems; engagement ID; time window with timezone.
2. Exact in-scope URLs/hosts/CIDRs/ports; explicit exclusions; allowed and forbidden techniques.
3. Rate limits, data-handling cap, stop conditions, emergency and lead contacts.
4. Check third-party AI provider policies; your client cannot authorize their infrastructure.

In the tool that sends probes:
5. Parse strictly; deny userinfo, backslashes, encoded separators, non-canonical IP literals.
6. Never in scope: cloud metadata, loopback, link-local.
7. Exact host match, port match, path prefix at segment boundary; exclusions override.
8. Resolve DNS once and connect to the checked IP; re-check redirects.
9. Log every decision; halt automatically on stop conditions and notify the emergency contact.
