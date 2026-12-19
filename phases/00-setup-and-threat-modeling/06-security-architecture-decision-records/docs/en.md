# Architecture Decision Records for Security Controls

## Learning Objectives

- Record a security decision with its threat, control, verification, and alternatives.
- Lint ADRs so each one points at a test that really exists and a threat that really exists.
- Manage accepted risk with an owner and an expiry that fails the build when it lapses.

## The Problem

Six months after launch, an auditor asks why the support bot can issue
refunds. Nobody remembers. The design doc says approvals are required; the
code accepts any approval flag; the test that was supposed to prove it was
deleted in a refactor. A "temporary" risk acceptance from last year has no
owner and no end date. This is how controls rot: the decision, the threat it
answered, and the evidence it works drift apart.

## The Concept

An **Architecture Decision Record** (ADR, popularized by Michael Nygard) is a
short, immutable, numbered document: context, decision, consequences. For
security, add machine-checkable fields that tie the decision to the rest of
this phase:

| Field | Links to | Lint rule |
| --- | --- | --- |
| `Threats` | Threat model rows (L01), lab findings (L02), requirement IDs (L04) | Every ID must exist in the threat register |
| `Controls` | What was built | Required |
| `Verification` | `path/to/test.py::test_name` | File must exist inside the repo and contain `def test_name(` |
| `Status` | Proposed / Accepted / Deprecated / Superseded | Must be one of these |
| `Supersedes` / `Superseded-By` | Older / newer ADR | Must be mutual, no cycles |
| `Type: risk-acceptance` + `Risk-Owner` + `Expires` | Accepted risk from L03's `open` rows | Owner required; warn ≤ 30 days; **fail after expiry**; only type allowed `manual:` verification |
| `Review-By` | Scheduled re-review | Warn when overdue |

ADRs are **append-only**: you never edit an accepted decision into a new
one. You write a new ADR that supersedes it, so the history of *why*
survives. The linter enforces that both sides of the link agree.

**Decision coverage.** Any threat in the register with no *Accepted* ADR is
a risk nobody has decided about. The linter lists them.

## Build It

- `code/adrs/` holds five sample ADRs for the support agent: a superseded
  naive approval (0001), ACL pre-filtering (0002), request-bound approvals
  (0003), a time-boxed risk acceptance for cost abuse (0004), and a proposed
  egress allowlist (0005).
- `code/main.py` parses each ADR's fields and sections, runs every lint rule,
  prints an index table, and lists threats without an accepted decision.

```bash
python3 code/main.py --today 2026-12-18
python3 code/main.py --strict           # warnings fail too; uses today's date
```

## Hands-On Lab

**Scenario.** You are the security reviewer for the support agent. Lessons
01–05 produced threats and requirements. Make the decisions auditable, then
watch the linter catch each way they usually rot.

**Step 1: Lint the decision log.**

```bash
cd phases/00-setup-and-threat-modeling/06-security-architecture-decision-records/code
python3 main.py --today 2026-12-18
```

```text
| ADR | Title | Status | Threats | Issues |
|---|---|---|---|---|
| ADR-0001 | Accept any supervisor approval for agent refunds | Superseded | TM-02 | ok |
| ADR-0002 | Apply document ACLs before vector ranking | Accepted | TM-03 | ok |
| ADR-0003 | Bind refund approvals to the exact request | Accepted | TM-02, AUTHZ-14, AUTHZ-15 | ok |
| ADR-0004 | Accept risk of no per-tenant token budget until Q1 | Accepted | COST-01 | ok |
| ADR-0005 | Egress allowlist for the agent's web-fetch tool | Proposed | SSRF-01 | ok |

Threats with no accepted decision: LAB-AC-001, LAB-PI-001, SSRF-01, TM-01

RESULT: PASS
```

ADR-0003's `Verification` points at a real test in lesson 04, and ADR-0005's
at a real test in lesson 05. Open them and confirm.

**Step 2: Time-travel the risk acceptance.**

```bash
python3 main.py --today 2027-03-10 | grep ADR-0004   # WARN: risk acceptance expires in 21 days
python3 main.py --today 2027-04-01 | tail -1          # RESULT: FAIL  (expired 2027-03-31)
```

An accepted risk is a loan, not a gift. The build reminds the owner before it
fails.

**Step 3: Delete a test the ADR depends on.** Simulate a refactor that
renames the test ADR-0002 cites:

```bash
cp -r adrs /tmp/adrs-lab
sed -i.bak 's/test_filters_never_return_forbidden_docs/test_renamed_in_refactor/' /tmp/adrs-lab/0002-*.md
python3 main.py --dir /tmp/adrs-lab --today 2026-12-18 | grep ADR-0002
# ERROR: verification test not found: test_renamed_in_refactor
```

**Step 4: Edit history instead of superseding it.** Make ADR-0001 look
current again, which is what teams do when they "just update the doc":

```bash
sed -i.bak 's/- Status: Superseded/- Status: Accepted/' /tmp/adrs-lab/0001-*.md
python3 main.py --dir /tmp/adrs-lab --today 2026-12-18 | grep -E "ADR-000[13]"
# ADR-0001 ... ERROR: has Superseded-By but Status is Accepted
# ADR-0003 ... ERROR: ADR-0001 must be Status: Superseded with Superseded-By: ADR-0003
rm -rf /tmp/adrs-lab
```

**Step 5: Close a decision gap.** `LAB-AC-001` (order lookup leaks another
customer's email, lesson 02) has no accepted decision. Write
`adrs/0006-ownership-check-in-order-service.md` with `Threats: LAB-AC-001`,
the ownership-check control, `Verification` pointing at
`phases/00-setup-and-threat-modeling/04-authorization-and-abuse-case-requirements/code/tests/test_main.py::test_cross_tenant_owner_match_is_still_denied`,
and all four sections. Rerun: `LAB-AC-001` disappears from the gap list.
Delete the file afterwards to keep the repository tests green, or update
`test_coverage_lists_threats_without_accepted_decision` if you keep it.

**Deliverable.** An ADR for one real security decision in a system you own,
passing `main.py --strict`, with a verification test that fails if the
control is removed.

## Prove It

```bash
cd code && python3 -m unittest discover -s tests
```

Tests prove the sample ADRs lint clean, missing or renamed verification
tests and paths outside the repo are errors, `manual:` verification is only
allowed for risk acceptances, acceptances warn before and fail after expiry
and require an owner, unknown threat IDs and statuses and missing sections
are errors, one-sided supersession and cycles are detected, overdue reviews
warn, and threats without an accepted decision are listed.

## Use It

- Keep ADRs in the repository next to the code (`docs/adr/`), reviewed in the
  same pull request as the control they describe. Tools such as `adr-tools`
  and `log4brains` handle numbering and publishing; this linter adds the
  security-specific checks.
- Run the linter in CI with `--strict` on the main branch, and without
  `--strict` on feature branches.
- Export the risk acceptances to your risk register; Phase 13 (Governance)
  builds on these records for audits.
- Feed the "threats with no accepted decision" list into planning.

## Exercises

1. Make `Verification` accept multiple tests and require all of them to exist.
2. Run each cited test from the linter and fail if it does not pass, not only if it exists.
3. Load the threat register from lesson 01's threat model output and lesson 04's requirement IDs instead of a constant.

## What This Does Not Protect

A test that exists can still test the wrong thing; review what it asserts.
The linter checks references and dates, not whether the decision is good.
`manual:` verification is trusted on its word. An attacker or careless
maintainer with commit rights can edit ADRs; branch protection and review
are what make them trustworthy records.
