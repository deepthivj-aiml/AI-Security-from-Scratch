# ADR-0005: Egress allowlist for the agent's web-fetch tool

- Status: Proposed
- Date: 2026-12-15
- Deciders: agent-platform, appsec
- Threats: SSRF-01
- Controls: strict URL canonicalization; deny userinfo, non-canonical IPs, metadata ranges; exact host allowlist
- Verification: phases/00-setup-and-threat-modeling/05-ethical-testing-scope-and-roe/code/tests/test_main.py::test_obfuscated_and_metadata_ips_never_in_scope

## Context
The agent can fetch URLs found in tickets. A poisoned ticket can point it at cloud metadata or internal services.

## Decision
Reuse the scope-guard parser as the egress policy for the fetch tool; resolve DNS once and connect to the checked IP.

## Consequences
Some legitimate links will be refused until added to the allowlist.

## Alternatives Considered
- Network-level egress proxy only: planned in addition, not instead.
