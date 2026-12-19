# ADR-0001: Accept any supervisor approval for agent refunds

- Status: Superseded
- Date: 2026-09-02
- Deciders: payments, support-platform
- Threats: TM-02
- Controls: approval flag on refund request
- Verification: phases/00-setup-and-threat-modeling/04-authorization-and-abuse-case-requirements/code/tests/test_main.py::test_non_supervisor_approval_rejected
- Superseded-By: ADR-0003

## Context
The support bot can propose refunds. Product wanted a human in the loop quickly.

## Decision
Refunds proposed by the bot run when the request carries `approved=true` from a supervisor session.

## Consequences
Fast to ship. An approval is not bound to the order or amount, so one approval can be replayed for a different refund (found in requirement AUTHZ-14).

## Alternatives Considered
- No agent refunds at all (rejected by product at the time).
