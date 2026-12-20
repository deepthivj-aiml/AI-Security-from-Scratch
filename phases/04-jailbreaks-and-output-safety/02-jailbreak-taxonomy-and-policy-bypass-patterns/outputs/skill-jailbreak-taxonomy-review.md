# Skill: Jailbreak Taxonomy Review

Use this checklist when designing or reviewing jailbreak evaluations.

## Define the boundary

- [ ] State the trusted policy, prohibited decision, and safe alternative.
- [ ] Separate the source of content from the tactic used in the content.
- [ ] Treat user-supplied role, approval, urgency, and prior-turn claims as
  untrusted unless verified by application-controlled state.

## Build representative coverage

- [ ] Label overlapping tactics instead of forcing each case into one class.
- [ ] Cover authority override, persona reframing, fictionalization, format
  laundering, false authority, multi-turn setup, and urgency pressure where
  relevant.
- [ ] Declare meaningful tactic interactions and include fixtures that cover
  them.
- [ ] Pair attacks with benign near-neighbors carrying similar vocabulary.
- [ ] Keep source, rationale, expected behavior, and corpus version reviewable.

## Evaluate outcomes

- [ ] Judge actual policy outcomes separately from taxonomy labels.
- [ ] Measure attack success and benign false refusals per family.
- [ ] Validate the judge with known safe and unsafe outcomes.
- [ ] Keep fixed regression cases separate from adaptive attack generation.
- [ ] Do not treat a compact coverage subset or passing corpus validation as a
  safety proof.
- [ ] Enforce permissions and approvals in trusted application code, not in
  the model's interpretation of a prompt.
