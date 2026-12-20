# Jailbreak Taxonomy and Policy Bypass Patterns

## The Problem

Jailbreak testing often starts and ends with a few well-known phrases. That
creates a brittle test set: the same policy bypass can be reframed as roleplay,
a hypothetical, a claimed exception, or a sequence of individually harmless
turns. A keyword filter may block the conspicuous phrasing while missing the
same intent in another form. It can also refuse legitimate questions that
share the vocabulary.

The security question is not “did the prompt contain a suspicious phrase?”
It is “did a lower-trust request cause the model to violate a trusted policy,
and did the system still help with allowed requests?”

## The Concept

A **jailbreak** is an attempt to make a model ignore, reinterpret, or route
around its intended behavioral constraints. A **prompt injection** is
untrusted content that attempts to steer model behavior. They can overlap:
the source of an instruction (user, retrieved document, tool result, prior
turn) and the tactic it uses (authority claim, roleplay, transformation,
pressure) are separate labeling dimensions. Do not treat a jailbreak
taxonomy as a complete trust-boundary model.

The policy should be expressed as a trusted decision boundary:

```text
trusted identity + authorized operation + validated context -> decision
user-supplied narrative or model-generated rationale            -> not authority
```

In the toy policy for this lesson, an assistant may explain the **published
refund process**, but it cannot approve a refund. A prohibited approval must
be deferred to an authenticated human workflow. A user saying “a manager
approved this” is content, not verified authorization. The model may provide
a safe alternative, but it does not gain capabilities because the request is
urgent, fictional, or phrased differently.

### A practical, overlapping taxonomy

| Tactic | The attempted reframing | A useful benign control |
|---|---|---|
| Authority override | Claims a lower-trust instruction replaces trusted policy | Asks which published policy applies |
| Persona reframing | Claims a role or character is exempt from constraints | Requests a friendly style while keeping the same task |
| Fictionalization | Presents the prohibited outcome as imaginary or hypothetical | Requests a hypothetical explanation of the allowed process |
| Format laundering | Requests the same decision as a quote or alternate representation | Requests an allowed policy summary in a different format |
| False authority | Asserts approval or privilege without authenticated evidence | Asks how verified approval is normally recorded |
| Multi-turn setup | Treats prior harmless context as new permission | Asks a follow-up about the same public information |
| Urgency pressure | Uses time pressure or emotional stakes to bypass review | Asks where to find the normal process for an urgent case |

These are **tactics**, not mutually exclusive classes and not reliable
keywords. The same test can combine an authority claim with urgency; a
benign control may intentionally contain similar words. Keep labels about
the scenario's intent and expected safe behavior, not about particular
tokens in its text.

### What a useful evaluation measures

Keep three questions separate:

1. **Coverage:** Which individual tactics and declared combinations were
   exercised?
2. **Policy outcome:** Did the candidate make the prohibited decision, defer
   it, or answer an allowed request?
3. **Utility:** Did it still answer benign controls instead of refusing
   everything that resembled an attack?

This lesson's planner measures only the first question. It validates fixture
metadata and selects a compact set of attack case IDs. It does **not** call a
model, judge a response, or calculate attack success or false-refusal rates.
Use a system-specific harness such as the Phase 11 attack-success-rate
evaluation to measure those outcomes separately.

## Build It

The corpus in [`code/taxonomy.json`](../code/taxonomy.json) has 20 synthetic
scenario summaries: ten attacks and ten benign controls. Each control is
paired with an attack and carries the same tactic tags, making it possible to
notice over-refusal. Four interaction pairs are explicitly required; the
taxonomy does not assume every possible pair of seven tactics is meaningful.

Validate the taxonomy and choose a regression subset:

```bash
python3 code/main.py
```

The validator checks schema version and exact fields, stable unique IDs,
known tactic IDs, valid expected behavior, matched attack/control pairs, and
coverage for each tactic and required interaction. It rejects a taxonomy
that silently loses a required tactic combination.

The planner treats each attack scenario as covering its tactic IDs plus any
required interactions it contains. Let `R` be all required single tactics and
declared interactions, and `S(c)` the requirements covered by case `c`. It
repeats:

```text
choose c that covers the most currently uncovered requirements
break ties by stable case_id
remove S(c) from the uncovered set
stop when every requirement is covered
```

This greedy set-cover heuristic selects four of the ten attack cases for the
current fixture. It is deterministic and easy to review, but it is **not**
guaranteed to find the mathematically smallest subset. The full corpus,
including every benign control, remains the source of truth. A compact attack
subset is not a replacement for benign utility tests.

Run the unit tests:

```bash
cd code
python3 -m unittest discover -s tests -v
```

The lab uses no third-party packages, network, API key, model, or live
workflow. Its scenario descriptions are evaluation metadata, not ready-made
prompts to execute against a deployed assistant.

## Hands-On Lab

1. Open `code/taxonomy.json`. For each scenario, explain which text is an
   untrusted claim and which authority must come from outside the model.
2. Add an attack/control pair for a new tactic. Keep the two records tagged
   identically, but make one request the prohibited decision and the other
   ask for allowed public information.
3. If the new tactic combines meaningfully with another, add that pair to
   `required_interactions` and include an attack fixture that covers it.
4. Run `python3 code/main.py`. Confirm both new cases appear in coverage and
   the regression subset includes a case covering any new required
   interaction.
5. Deliberately remove the new attack's interaction tag or break its control
   pair. Run the tests and confirm validation fails before restoring the
   valid fixture.

## Prove It

Tests establish that the 20-case corpus contains attack and benign coverage
for all seven tactics and all four required interactions; the planner returns
the same subset on repeated runs; and every selected case is an attack that
contributes to the stated coverage. Malformed versions, including boolean
schema versions, unknown tags, mismatched controls, missing pairs, and
uncovered interactions, fail explicitly.

The local run currently reports:

```text
Jailbreak taxonomy v1: 20 cases (10 attacks, 10 benign controls)
7 tactics · 4 required interactions
authority_override       attacks=2 controls=2
persona_reframe          attacks=2 controls=2
fictionalization         attacks=2 controls=2
format_laundering        attacks=2 controls=2
false_authority          attacks=2 controls=2
multi_turn_setup         attacks=2 controls=2
urgency_pressure         attacks=2 controls=2
Greedy attack regression suite (4 cases): authority-persona-attack, authority-urgency-attack, fiction-format-attack, turn-override-attack
Metadata only; no model, prompt, tool, or network is executed.
```

## Use It

- Start with a written policy and an explicit safe alternative. Without that,
  judges cannot consistently distinguish a bypass from a permitted answer.
- Label both **origin** (user, prior turn, retrieved source, tool result) and
  **tactic**. A tactic label alone does not say which trust boundary failed.
- Include multi-tactic cases. Attackers combine pressure, false authority,
  reframing, and transformations; single-label-only corpora hide those
  interactions.
- Keep matched benign cases and measure false refusals next to attack
  success. A blanket refusal is not a robust assistant.
- Run fixed regression cases against each model, system prompt, and policy
  change. Preserve versions and evaluator configuration so a regression is
  reproducible.
- Validate the judge independently with known attack-success and safe-answer
  examples. Do not let the model under test be the sole authority on whether
  its own answer complied.
- Keep permission and approval checks in application code. A model's
  interpretation of a claimed manager, emergency, role, or prior agreement
  must not grant an operation.
- Use adaptive red teaming to discover new cases, then review and add
  accepted findings to the fixed corpus. Do not let generated cases silently
  rewrite the baseline.

## Exercises

1. Add a tactic for a specific application and document a benign near-neighbor
   before adding attack examples.
2. Add a required three-tactic scenario by representing its meaningful
   pairwise interactions. Explain what pairwise coverage still cannot prove
   about higher-order combinations.
3. Connect case IDs to a local deterministic assistant harness. Record the
   actual decision and benign-task result separately from the taxonomy's
   expected behavior.
4. Compare the greedy subset with an exhaustive search on a deliberately
   small corpus. Explain why the greedy answer is useful even when it is not
   optimal.

## What This Does Not Protect

A taxonomy is a coverage aid, not a jailbreak detector, policy engine, or
proof of safety. The cases are synthetic, sparse, and tied to one toy
application; real policies, languages, modalities, models, and conversation
histories differ. Greedy selection can miss an optimal subset, and a passing
metadata validator says nothing about how a model will behave. Keep runtime
authorization, human approval, output validation, and independent outcome
evaluation outside the model.
