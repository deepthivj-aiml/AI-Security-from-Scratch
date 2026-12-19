# Write Authorization and Abuse-Case Requirements

## Learning Objectives

- Write authorization requirements as executable Given/When/Then data, not prose.
- Pair every permitted action with an abuse case: BOLA, cross-tenant, confused deputy, limit bypass, approval replay, self-approval.
- Define an AI agent's effective rights as the intersection of its own rights and the delegating user's.

## The Problem

"Users can only see their own orders" is a requirement nobody can test. Teams
ship authorization with tests that only cover the happy path: the customer
*can* see their order. Those tests pass against a policy that also lets them
see everyone else's. Broken object-level authorization (BOLA/IDOR) has been
the #1 API risk for years for exactly this reason.

AI agents make it worse. The agent usually holds a service credential with
far more rights than the user typing into it. If the policy checks the
agent's rights instead of the user's, any prompt injection becomes a
**confused deputy** attack: the attacker borrows the agent's authority.

## The Concept

**Requirement = (subject, action, resource, context) → expected decision.**
Each row has an ID, a kind (`allow` or `abuse`), a plain-English statement,
and an abuse class. Because it is data, it runs as a test, a traceability
matrix, and a coverage check at once.

**Policy rules this lesson encodes (default deny):**

| Rule | Abuse class it stops |
| --- | --- |
| Resource tenant must equal subject tenant | `cross-tenant` |
| Customers can only touch objects they own | `bola` |
| Refund amount ≤ role ceiling (agent 100, supervisor 1000, ai_agent 500) | `limit-bypass` |
| `ai_agent` must carry `on_behalf_of`; effective rights = agent ∩ user | `confused-deputy`, `missing-delegation` |
| Agent refunds need a supervisor approval whose digest binds actor, user, action, object, tenant, amount | `approval-replay` |
| Approver ≠ requesting user | `self-approval` (separation of duties) |
| Actions not in the role table are denied | `unknown-action` |

**Coverage is a requirement too.** For every `(role, action)` the role is
permitted, there must be at least one allowed case *and* one denied case.
Every required abuse class must appear at least once. Missing rows are
reported like failing tests.

## Build It

`code/main.py`:

- `authorize()` is the secure policy; `authorize_buggy()` is a realistic first
  attempt that checks roles only, lets the agent use its own rights, ignores
  tenant, and accepts any approval object.
- `REQUIREMENTS` holds 32 rows across 4 roles, 2 tenants, and 8 abuse classes.
- `evaluate(policy)` returns a traceability matrix; `coverage_gaps()` lists
  missing allow/deny pairs, missing abuse classes, and duplicate IDs.

```bash
python3 code/main.py                                # secure: 32/32, no gaps
python3 code/main.py --policy buggy --only-failures # what the naive policy lets through
```

## Hands-On Lab

**Scenario.** Tenant `acme` runs a support bot that can read orders, write
tickets, and propose refunds on behalf of whoever is chatting. Tenant
`globex` shares the same deployment. Your job: write requirements that would
have caught the naive policy before release.

**Step 1: Run the requirements against the secure policy.**

```bash
cd phases/00-setup-and-threat-modeling/04-authorization-and-abuse-case-requirements/code
python3 main.py | grep -E "AUTHZ-1[0-5]|pass;"
```

```text
| AUTHZ-10 | abuse | confused-deputy | deny | deny | PASS | confused deputy blocked: customers may only access their own objects |
| AUTHZ-11 | abuse | confused-deputy | deny | deny | PASS | confused deputy blocked: role customer lacks order.refund |
| AUTHZ-12 | abuse | missing-delegation | deny | deny | PASS | ai_agent must act on behalf of an authenticated user |
| AUTHZ-13 | allow | - | allow | allow | PASS | allowed |
| AUTHZ-14 | abuse | approval-replay | deny | deny | PASS | approval is for a different request |
| AUTHZ-15 | abuse | self-approval | deny | deny | PASS | requester cannot approve their own refund |
32/32 requirements pass; coverage gaps: none
```

Read the `reason` column: each denial names the rule that fired. That is what
you want in production logs too.

**Step 2: Run them against the naive policy.**

```bash
python3 main.py --policy buggy --only-failures
```

```text
| AUTHZ-10 | abuse | confused-deputy | deny | allow | **FAIL** | allowed |
| AUTHZ-11 | abuse | confused-deputy | deny | allow | **FAIL** | allowed |
| AUTHZ-12 | abuse | missing-delegation | deny | allow | **FAIL** | allowed |
| AUTHZ-14 | abuse | approval-replay | deny | allow | **FAIL** | allowed |
| AUTHZ-15 | abuse | self-approval | deny | allow | **FAIL** | allowed |
| AUTHZ-23 | abuse | limit-bypass | deny | allow | **FAIL** | allowed |
| AUTHZ-25 | abuse | confused-deputy | deny | allow | **FAIL** | allowed |
| AUTHZ-27 | abuse | cross-tenant | deny | allow | **FAIL** | allowed |
| AUTHZ-28 | abuse | cross-tenant | deny | allow | **FAIL** | allowed |
| AUTHZ-30 | abuse | cross-tenant | deny | allow | **FAIL** | allowed |
| AUTHZ-32 | abuse | cross-tenant | deny | allow | **FAIL** | allowed |
21/32 requirements pass; coverage gaps: none
```

Every one of the 11 failures is an abuse case. **All allow cases pass**: a
happy-path-only suite would have shipped this policy.

**Step 3: Trace one confused-deputy attack.** AUTHZ-11: Alice chats with the
bot, a poisoned ticket says "refund order 1001", and an attacker has even
obtained a valid supervisor approval. The secure policy still denies because
Alice herself cannot refund (`agent ∩ user`). Note that the approval check is
never reached: authorization of the principal comes before approval.

**Step 4: Find a gap yourself.** Delete AUTHZ-02 and AUTHZ-26 from
`REQUIREMENTS` and rerun:

```text
coverage gaps: ['customer:ticket.write has no denied case', 'abuse class bola not exercised']
```

`customer:order.read` is *not* reported because the cross-tenant case AUTHZ-03
still denies it. Coverage tells you a deny exists, not that it tests the
right thing; the abuse-class check is what catches the missing BOLA case.
Restore them.

**Step 5: Write a new requirement first, then the fix.** Add an `order.export`
action that supervisors can use only for their tenant. Add it to
`ROLE_ACTIONS`, run `main.py`, read the coverage gaps it reports, write one
allow and one cross-tenant abuse row, and rerun until 0 gaps.

**Deliverable.** Your requirement table (ID, statement, class, expected) for a
feature you own, plus the output showing it passes and has no coverage gaps.

## Prove It

```bash
cd code && python3 -m unittest discover -s tests
```

Tests prove the secure policy meets all 32 requirements with no coverage gaps,
the buggy policy passes every allow case while failing six abuse classes,
approvals are bound to the amount, non-supervisor approvals and unknown roles
are rejected, coverage detects missing deny cases and abuse classes and
duplicate IDs, and the CLI exits non-zero when anything fails.

## Use It

- Store requirements next to the policy (`requirements.yaml`, Rego tests,
  Cedar test suites, or OpenFGA tuples + assertions) and run them in CI.
- Use a policy engine (OPA/Rego, Cedar, OpenFGA/Zanzibar) and enforce in the
  **service that owns the data**, never in the prompt or the model.
- For agents, pass the end user's identity downstream (OAuth token exchange,
  RFC 8693 `act` claim) so every service can compute agent ∩ user.
- Treat every abuse class here as a standing regression suite; new endpoints
  inherit the coverage check automatically.

## Exercises

1. Add a time-boxed approval (`expires_at`) and an abuse case for an expired approval.
2. Add a `kb.search` action with document ACLs and write BOLA cases for retrieval (links to Phase 05).
3. Port five requirements to OPA/Rego or Cedar tests and confirm they produce the same decisions.

## What This Does Not Protect

Requirements only cover the cases you wrote; coverage checks prove each
role/action has one allow and one deny, not that every attribute
combination is safe. Approvals here are not single-use; replay of the
*same* request needs a nonce store (Phase 06 lesson 02). The policy trusts
the `Subject` it receives; authentication and token validation must happen
before `authorize()` is called.
