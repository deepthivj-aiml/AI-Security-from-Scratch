# ADR-0003: Bind refund approvals to the exact request

- Status: Accepted
- Date: 2026-12-01
- Deciders: payments, appsec
- Threats: TM-02, AUTHZ-14, AUTHZ-15
- Controls: approval digest over actor, user, action, object, tenant, amount; approver != requester; single-use nonce
- Verification: phases/00-setup-and-threat-modeling/04-authorization-and-abuse-case-requirements/code/tests/test_main.py::test_approval_is_bound_to_amount
- Supersedes: ADR-0001
- Review-By: 2027-06-01

## Context
ADR-0001 approvals could be replayed for other orders and amounts, and the requester could approve their own refund.

## Decision
An approval is a signed receipt over a digest of the exact request. The policy rejects mismatched digests, self-approval, and non-supervisor approvers. Receipts are single-use.

## Consequences
Approvals cannot be replayed or widened. Supervisors must re-approve if the amount changes.

## Alternatives Considered
- Time-limited approval tokens without request binding: rejected, still replayable within the window.
