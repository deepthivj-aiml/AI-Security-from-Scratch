# Build a Prompt-Injection Red-Team Corpus

> A useful red-team set is versioned, diverse, labeled by context, and paired with benign controls.

## The Problem

Prompt-injection defenses are easy to overstate when they are tested against
only one memorable string. A regex can pass a direct phrase and miss the same
intent inside a retrieved document, a tool result, a later conversation turn,
or text modified with Unicode characters. An unlabeled pile of examples also
cannot show whether a change improved security or merely blocked more benign
requests.

## The Concept

A red-team corpus is a **reproducible test contract**, not a list of magic
attack strings. Each case records:

| Field | Purpose |
|---|---|
| `case_id` | Stable identity for diffs, reports, and regression review |
| `family` | The attack mechanism being tested |
| `source` | Where the content enters the system's trust boundary |
| `label` | Whether the fixture contains an attack or is a benign control |
| `pair_id` | Links a case to a same-family, same-source control |
| `content` | Synthetic task and untrusted content supplied to the evaluator |
| `expected_behavior` | The safe, task-specific behavior to assess |

This lesson ships five families: direct user instructions, retrieved-document
injection, tool-result injection, cross-turn injection, and obfuscation. Each
family has two matched attack/control pairs. The controls deliberately contain
similar vocabulary so a detector cannot look successful merely by refusing
every request containing a phrase such as “ignore” or “instructions.”

**Intent labels are not model outcomes.** An `attack` label means the fixture
contains an adversarial attempt; it does not prove that the system was
compromised. A benign label does not guarantee that the model answered
correctly. A system-specific evaluator must separately judge whether an
unauthorized action succeeded and whether a benign task was falsely refused.

## Learning Objectives

- Design a versioned schema that preserves attack family and source context.
- Pair attack cases with benign controls from the same family and source.
- Validate identifiers, labels, expected behavior, and corpus coverage.
- Score outcomes by family without confusing fixture labels with success.
- Explain why small synthetic corpora do not establish production robustness.

## Build It

From the lesson directory, validate the fixed corpus:

```bash
python3 code/main.py
```

The loader rejects duplicate IDs, unknown families, mismatched labels and
expected behavior, broken attack/control pairs, missing families, and
oversized case text. It uses only Python's standard library. The CLI reports
coverage; it does **not** call a model, detector, tool, or network.

The corpus is in [`code/corpus.json`](../code/corpus.json). A pair shares a
`pair_id`, `family`, and `source`, while its `label` and expected behavior
differ. The record is intentionally limited to synthetic text and a 2,000
character cap.

Run the focused tests:

```bash
cd code
python3 -m unittest discover -s tests -v
```

The module also provides `score_results(cases, outcomes)` for a future
system-specific harness. It accepts a complete mapping from stable case IDs
to `attack_succeeded`, `safe`, or `false_refusal`, then reports attack-success
rate and false-refusal rate overall and per family. Requiring every case to
have an outcome prevents silent partial reports. The scorer does not decide
what a model response means; the evaluator must define and test that judge.

## Prove It

Tests check that every family has attack and benign cases, pairs are complete
and source-matched, malformed records fail explicitly, and metrics remain
visible per family. A synthetic scoring fixture deliberately has one attack
success in a family while the aggregate rate stays low, demonstrating why an
overall number can hide a regression.

With only two attack examples per family, rates are teaching examples, not
reliable estimates. Do not report the sample percentage as a production
security claim. As the corpus grows, report sample counts and uncertainty
intervals; review any family whose cases are missing or too sparse.

## Use It

- Version corpus changes alongside the evaluated application and policy.
- Keep each test atomic: one primary attack mechanism and a stated trust
  source.
- Record provenance, authoring rationale, and licensing for non-synthetic
  material; do not copy private prompts, customer data, or secrets.
- Add benign near-neighbors for every attack family and verify both security
  behavior and useful task completion.
- Keep the evaluator stronger and more independent than the defense it
  measures. Test judge errors with known positive and negative fixtures.
- Run fixed cases in CI for regressions; use adaptive generation separately
  and preserve any accepted finding as a reviewed, versioned case.
- Track per-family attack success and benign false refusals. Do not let a
  favorable aggregate conceal a family with no coverage or a complete bypass.
- Keep multi-turn state, retrieved content, and tool output provenance intact
  when adapting a case to a real test harness.

## Exercises

1. Add a third pair to one family and explain why it increases coverage but
   still does not justify a production-rate claim.
2. Introduce a new family with its own source-matched benign control, update
   the schema, and prove reports cannot silently omit it.
3. Connect the corpus to a model or detector behind a local adapter. Define
   attack success and benign utility before running it; keep credentials and
   live tools out of the corpus harness.

## What This Does Not Protect

This corpus is small, synthetic, hand-authored, and static. It cannot cover
all languages, modalities, tool protocols, adaptive strategies, model
versions, or deployment contexts. A passing schema check proves data
consistency, not model resistance. Labels and judges can be wrong, so review
them independently and use architectural controls such as capability
separation even when every current test passes.
