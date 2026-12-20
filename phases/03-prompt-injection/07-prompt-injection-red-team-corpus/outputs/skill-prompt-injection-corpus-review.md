# Skill: Prompt-Injection Corpus Review

Use this checklist before adding or changing prompt-injection evaluation
fixtures.

## Case quality

- [ ] Assign each case a stable, unique ID and one primary attack family.
- [ ] Record the trust source: direct user, conversation history, retrieved
  document, or tool result.
- [ ] Keep examples synthetic and free of customer data, secrets, and live
  targets.
- [ ] State the safe expected behavior for the specific task.
- [ ] Keep attack intent labels distinct from observed system outcomes.

## Controls and coverage

- [ ] Pair every attack with a benign control from the same source and family.
- [ ] Include lexical near-neighbors to catch overbroad refusals.
- [ ] Track attack and control counts per family; flag missing and sparse
  families.
- [ ] Preserve provenance and review rationale for any non-synthetic case.

## Evaluation

- [ ] Define attack success as an unauthorized outcome, not a suspicious string.
- [ ] Define false refusal and benign-task completion separately.
- [ ] Validate judge behavior with known positive and negative examples.
- [ ] Report sample counts, per-family results, and uncertainty.
- [ ] Preserve the corpus version and exact system/evaluator configuration for
  regressions.
- [ ] Keep fixed regression tests separate from adaptive attack generation.

A corpus is a finite test set, not a proof of safety. Keep authorization and
capability checks independent of model-facing detection and evaluation.
