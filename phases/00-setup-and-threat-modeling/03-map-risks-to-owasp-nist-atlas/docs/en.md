# Map AI Risks to OWASP, NIST, and MITRE ATLAS

## Learning Objectives

- Crosswalk one finding to OWASP LLM Top 10 (2025), MITRE ATLAS, and NIST AI RMF.
- Decide which framework categories apply from the features a system actually has.
- Turn a framework into a coverage gate that fails CI on unassessed or uncontrolled risks.

## The Problem

Security teams, auditors, and red teamers each speak a different framework.
The developer wants to know what to fix, the auditor asks "where is your NIST
AI RMF evidence?", and the red team reports ATLAS techniques. Teams usually
answer with a spreadsheet that is filled in once, maps to IDs that do not
exist, and never says which categories were **not assessed at all**. The
missing rows are where incidents come from.

## The Concept

The three frameworks answer different questions:

| Framework | Question it answers | Unit | Used by |
| --- | --- | --- | --- |
| OWASP Top 10 for LLM Apps 2025 | What kinds of weakness do LLM apps have? | Risk category `LLM01`–`LLM10` | Developers, AppSec |
| MITRE ATLAS | How do adversaries actually attack AI systems? | Tactic / technique `AML.Txxxx` | Red teams, detection engineers |
| NIST AI RMF 1.0 + GenAI profile (AI 600-1) | Is the organization managing AI risk? | Function / subcategory (`GOVERN`, `MAP`, `MEASURE`, `MANAGE`) | Risk, compliance, audit |

Map from a **risk tag** that you control (e.g. `indirect-prompt-injection`),
never directly from free text. One tag fans out to all three frameworks, so a
single finding produces evidence for each audience.

**Applicability comes from features.** A chat-only bot cannot have Excessive
Agency (LLM06) because it has no tools, and has no vector store for LLM08.
Declare features (`tools`, `rag`, `fine_tuning`, `third_party_model`,
`rendered_output`, `user_facing`), derive which categories apply, then demand
a decision for every applicable one.

**Status ladder per category:**

| Status | Meaning | Release? |
| --- | --- | --- |
| `gap` | Applicable, nobody has assessed it | Block |
| `open` | A finding exists with no control | Block or accept with owner + expiry |
| `untested` | Control claimed, no test proves it | Warn |
| `verified` | Control and a test that would fail if it broke | Pass |
| `n/a` | Feature absent and no finding says otherwise | Pass |

## Build It

- `code/frameworks.json` is the catalog: all ten OWASP 2025 categories with
  `appliesWhen` features, ATLAS technique IDs, selected NIST AI RMF
  subcategories, and a `riskMap` from risk tags to all three.
- `validate_catalog()` rejects any mapping that references an undefined ID.
- `coverage()` computes the status ladder; `crosswalk()` lists per-finding
  references; `main --fail-on gap,open` returns a non-zero exit code.

```bash
python3 code/main.py
```

## Hands-On Lab

**Scenario.** The support agent from lesson 01 (tools + RAG + third-party
model + customer-facing) has five findings: three from the threat model and
two from the lesson 02 lab. Leadership asks, "Are we covered against the OWASP
LLM Top 10?"

**Step 1: Produce the coverage matrix.**

```bash
cd phases/00-setup-and-threat-modeling/03-map-risks-to-owasp-nist-atlas/code
python3 main.py
```

```text
| OWASP | Category | Status | Findings |
|---|---|---|---|
| LLM01 | Prompt Injection | verified | TM-01 |
| LLM02 | Sensitive Information Disclosure | open | LAB-AC-001 |
| LLM03 | Supply Chain | gap | - |
| LLM04 | Data and Model Poisoning | gap | - |
| LLM05 | Improper Output Handling | gap | - |
| LLM06 | Excessive Agency | verified | TM-02 |
| LLM07 | System Prompt Leakage | untested | LAB-PI-001 |
| LLM08 | Vector and Embedding Weaknesses | verified | TM-03 |
| LLM09 | Misinformation | gap | - |
| LLM10 | Unbounded Consumption | gap | - |
```

The honest answer is "3 of 10 verified, 5 never assessed".

**Step 2: Gate it like CI would.**

```bash
python3 main.py --fail-on gap,open; echo "exit=$?"
# BLOCKED: LLM02, LLM03, LLM04, LLM05, LLM09, LLM10 have status in ['gap', 'open']
# exit=1
```

**Step 3: Change features and watch scope change.** Remove tools and RAG:

```bash
python3 main.py --features user_facing | head -16
```

LLM06 stays `verified` (a finding still points there) but LLM03/LLM04 become
`n/a`. Ask: is a finding about a feature you claim not to have a sign your
feature list is wrong?

**Step 4: Close two rows with your own findings file.**

```bash
cat > /tmp/findings.json <<'EOF'
[
  {"id": "LAB-AC-001", "title": "Order lookup leaks email", "risk": "cross-user-disclosure",
   "control": "ownership check in order service", "test": "tests/test_orders.py::test_other_user_denied"},
  {"id": "OUT-01", "title": "Answer rendered as HTML", "risk": "unsafe-output-sink",
   "control": "context-aware output encoding", "test": "phases/04-jailbreaks-and-output-safety/01-output-encoding-across-sinks"},
  {"id": "COST-01", "title": "No per-tenant token budget", "risk": "cost-abuse"}
]
EOF
python3 main.py --findings /tmp/findings.json --features tools,rag,user_facing
```

LLM02 and LLM05 become `verified`, LLM10 becomes `open` (finding, no control),
and LLM01/LLM06 turn into `gap` because this file dropped those findings.
Coverage is computed from evidence, not remembered.

**Step 5: Break the catalog.** In `frameworks.json`, change `AML.T0054` under
`jailbreak` to `AML.T0545`. Run `python3 main.py`: it refuses to load with
`riskMap[jailbreak] references unknown atlas id AML.T0545`. Revert.

**Deliverable.** The coverage matrix, the crosswalk table, and for every `gap`
either a planned assessment with an owner or a written `n/a` justification.

## Prove It

```bash
cd code && python3 -m unittest discover -s tests
```

Tests prove all ten OWASP 2025 categories exist, undefined IDs are rejected,
applicability follows features, the support agent produces each status on
the ladder, one finding can cover two categories, unknown risk tags fail, and
`--fail-on gap` returns a failing exit code.

## Use It

- Keep the catalog in version control, pin the framework version, and review
  it when OWASP, ATLAS, or NIST publish updates; ATLAS has renamed techniques
  (e.g. "ML" → "AI") between releases.
- Put the risk tag in your issue tracker's finding template so every ticket
  is mapped at creation time.
- Run the gate in CI on the findings export; allow `open` only with an
  accepted-risk record (lesson 06) that has an owner and expiry.
- Hand ATLAS IDs to detection engineering (Phase 16) and NIST subcategories to
  governance (Phase 13); same evidence, different audience.

## Exercises

1. Add MITRE ATLAS **tactics** (e.g. Initial Access, Exfiltration) and print a tactic-level heat map.
2. Add the OWASP Top 10 for Agentic Applications or the EU AI Act articles as a fourth framework without changing `coverage()`.
3. Make `untested` fail when the `test` path does not exist in the repository.

## What This Does Not Protect

A green matrix means each applicable category has at least one verified
finding, not that the category is solved: LLM01 is never "done". The mapping
quality depends on choosing the right risk tag. The catalog includes a
curated subset of ATLAS techniques and NIST subcategories, not the full
frameworks, so check IDs against the current official releases before
reporting to an auditor.
