# ADR-0004: Accept risk of no per-tenant token budget until Q1

- Status: Accepted
- Type: risk-acceptance
- Date: 2026-12-10
- Deciders: platform, finance
- Threats: COST-01
- Controls: global provider spend alert at 80% of monthly budget
- Verification: manual: monthly spend review
- Risk-Owner: platform-lead@acme.test
- Expires: 2027-03-31

## Context
A single tenant can consume the shared model budget (OWASP LLM10). Per-tenant metering needs billing changes.

## Decision
Accept the risk until 2027-03-31 with a global spend alert as a compensating control.

## Consequences
One abusive tenant can still cause cost spikes for up to a day before the alert fires.

## Alternatives Considered
- Ship a hard global rate limit now: rejected, would throttle all tenants equally.
