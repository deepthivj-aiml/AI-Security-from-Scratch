# Authorization Models for AI Workflows

> Evaluate every proposed data or tool action against trusted identity, policy, and the exact resource.

**Type:** Build  
**Languages:** Python  
**Prerequisites:** [Identity, Authentication, and Session Boundaries](../../03-identity-authentication-and-session-boundaries/docs/en.md)  
**Time:** ~60 minutes

## Learning Objectives

- Distinguish role-based, attribute-based, and relationship-based authorization.
- Build a deny-by-default policy decision point for an AI workflow.
- Bind an authorization decision to the exact principal, action, and resource.
- Test tenant isolation, ownership, clearance, and role boundaries.

## The Problem

A support agent retrieves an order and may update a support ticket. The model
proposes `ticket:update` for a ticket ID. If the backend trusts a role such as
`support-agent` without checking the ticket's tenant and owner, a prompt
injection or ordinary client bug can turn a legitimate tool capability into
cross-tenant access or an update to another customer's record.

Authentication establishes the principal; it does not grant every action.
Authorization must evaluate the request's exact action and the authoritative
resource record. A model-proposed action is a request to consider, not a
policy decision.

## The Concept

This lab composes three common policy models:

| Model | Question | Example attribute |
| --- | --- | --- |
| RBAC | Does a trusted role grant this action? | `support-agent` may `ticket:update` |
| ABAC | Do subject and resource attributes satisfy policy? | principal and ticket have the same tenant; clearance covers classification |
| ReBAC | Does the required relationship exist? | caller owns the ticket, or has the support-lead relationship |

A policy decision point (PDP) evaluates a request; a policy enforcement point
(PEP) blocks the operation unless that exact request was allowed. The backend
constructs the principal from verified authentication and loads resource
attributes from its own data store. Do not accept roles, tenant IDs,
clearance, ownership, or a decision object from the model or request body.

**Deny by default:** only known action/resource combinations are considered.
Tenant isolation is mandatory for every action. A role grant does not bypass
ownership or classification checks. The final decision is bound to the exact
request so an allow for `ticket:read` cannot be reused for `ticket:update` or
for a different resource.

For AI systems, enforce policy at each boundary: retrieval before content
enters model context, tool execution before side effects, and access to
conversation or audit data. Authorization does not make retrieved content
safe; prompt-injection defenses still apply.

## Build It

`code/main.py` models four policy inputs:

- `Principal`: server-verified subject, tenant, roles, and clearance.
- `Resource`: authoritative kind, tenant, owner, and classification.
- `Request`: one exact action on one resource by one principal.
- `Decision`: allow/deny plus a non-sensitive reason code, bound to that
  request.

`authorize()` rejects unknown actions, mismatched resource kinds, missing
role grants, cross-tenant access, wrong-owner access, and insufficient
clearance. `enforce()` refuses a denied decision or a decision reused with a
different request.

## Hands-On Lab

**Scenario.** A support agent can read and update tickets in its tenant, but
may update only tickets it owns. A support lead can handle another ticket in
the same tenant. Neither role can cross tenant boundaries. Restricted
knowledge documents require restricted clearance. The model can propose a
ticket action, but the backend remains the policy enforcement point.

**In the browser:** Select **Open playground**, choose a scenario, and predict
which check will stop it before clicking **Run scenario**. Use the
agent's own-ticket update as the allowed baseline:

| Change | First blocking check |
| --- | --- |
| Keep the same ticket but switch Alice from support agent to customer | Role grant: owning the ticket does not grant `ticket:update` |
| Keep the support-agent role but select another owner's ticket | Ownership: the role grant alone does not permit this update |
| Use a support lead on a ticket in another tenant | Tenant boundary: the ownership exception never runs |
| Read a restricted document with internal clearance | Clearance: passing the tenant and role checks is not enough |

The animated flow shows the actual Python checks in order. It uses fixed
synthetic inputs and does not retrieve data or execute tools.

**In the terminal:** Run the same cases and check the policy with unit tests.

Run from the repository root:

```bash
cd phases/02-security-foundations/04-authorization-models-for-ai-workflows
python3 code/main.py
```

The demo prints policy outcomes, not conversation contents or resource IDs:

```output
[
  {"event": "authorization", "subject": "alice", "action": "ticket:update", "outcome": "allow", "reason": "allow"},
  {"event": "authorization", "subject": "alice", "action": "ticket:update", "outcome": "deny", "reason": "role_not_granted"},
  {"event": "authorization", "subject": "alice", "action": "ticket:update", "outcome": "deny", "reason": "relationship_mismatch"},
  {"event": "authorization", "subject": "lead", "action": "ticket:update", "outcome": "deny", "reason": "tenant_mismatch"},
  {"event": "authorization", "subject": "analyst", "action": "knowledge:read", "outcome": "deny", "reason": "insufficient_clearance"}
]
```

Run the tests:

```bash
python3 -m unittest discover -s code/tests
```

For the boundary check, isolate the relevant test:

```bash
python3 -m unittest discover -s code/tests -k test_support_lead_can_cross_owner_but_not_tenant
```

Explain why a role that can act on another owner's ticket still cannot act
across tenants. Use the browser trace to identify the first denied check.

**Deliverable:** the passing tests plus a policy table naming the role,
tenant, ownership, and clearance conditions for each allowed action.

## Prove It

```bash
cd code && python3 -m unittest discover -s tests
```

Tests cover role grants, action/resource matching, owner relationships,
support-lead boundaries, tenant isolation, clearance, deny-by-default, and
decision reuse. They use deterministic in-memory records and make no network
requests or real tool calls.

## Use It

- Model policy as explicit action/resource rules; avoid broad `admin` or
  wildcard grants for agent workloads.
- Use RBAC for stable job permissions, ABAC for tenant/classification and
  risk context, and ReBAC for ownership or delegation relationships.
- Resolve the resource and its security attributes on the server. Never let
  a model choose the tenant, owner, clearance, or principal used for checks.
- Enforce immediately before each read or side effect. For high-impact
  writes, also use request-bound approvals, idempotency, and an audit trail.
- Log a decision ID, action, principal, and safe reason code; avoid logging
  prompts, secrets, or unnecessary resource data.
- Review policy changes as security-sensitive code and test both allow and
  deny cases, including cross-tenant and privilege-escalation attempts.

## Exercises

1. Add a `document:read` action with ABAC constraints for tenant and
   classification, then prove a lower-clearance principal is denied.
2. Add a delegated principal and require its scopes to be a subset of the
   original principal's scopes.
3. Add a policy version to audit events and test that a policy change does
   not reuse an old decision.

## What This Does Not Protect

The in-memory policy is a teaching model, not a complete policy language or
distributed PDP. It assumes identity and resource attributes are already
trusted and current. It does not prevent prompt injection, make a
misclassified resource safe, or replace approval and transaction controls
for high-impact actions.
