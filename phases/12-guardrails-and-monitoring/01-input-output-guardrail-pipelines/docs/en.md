# Input and Output Guardrail Pipelines

## The Problem

An input filter can reject too much, miss a threat, or pass unbounded text into
an expensive workflow. An output filter can accept malformed data, fabricate a
citation, expose sensitive material, or let HTML execute in a browser. One
classifier cannot reliably solve all of these different failure modes.

## The Concept

A guardrail pipeline is a sequence of checks around an AI operation. Each stage
has a narrow contract, an explicit failure decision, and a traceable outcome:

1. **Input contract:** validate shape, normalize Unicode, and enforce byte and
   control-character limits before expensive work.
2. **Policy:** allow only known operations. Do not treat a model's safety score
   or a prompt phrase as authorization.
3. **Output contract:** parse structured output, reject extra fields, and bound
   size and collection counts.
4. **Provenance:** verify citations against the retrieval set authorized for
   this request.
5. **Sensitive-data check:** detect a synthetic canary marker and block its
   disclosure.
6. **Sink handling:** encode text for the actual output context. HTML encoding
   is not SQL, shell, or URL encoding; use the relevant control at each sink.

This lab makes the checks deterministic and observable. The fixed scenarios
stand in for user input, retrieved IDs, and model output. It does not contain a
model, network call, database, or real secret.

## Learning Objectives

- Decompose input and output safety into independently testable stages.
- Fail closed on invalid shape, unsupported actions, malformed output, and
  unverified citations.
- Bound input and output by encoded bytes rather than character count alone.
- Encode an allowed string for its HTML text sink without blocking benign markup.
- Explain why guardrails complement, but do not replace, authorization and
  least-privilege tool boundaries.

## Build It

```bash
cd phases/12-guardrails-and-monitoring/01-input-output-guardrail-pipelines/code
python3 main.py
```

The pipeline records a state for every stage. A block stops processing and marks
downstream stages skipped. On success, the result preserves verified source IDs
and provides HTML-escaped text separately from the original summary.

### Walk the trace

```text
normal: ALLOW — guardrail_checks_passed
  input:passed → policy:passed → schema:passed → provenance:passed → sensitive:passed → render:passed
oversized: BLOCK — empty_or_oversized_input
  input:blocked → policy:skipped → schema:skipped → provenance:skipped → sensitive:skipped → render:skipped
unknown-action: BLOCK — action_not_allowed
bad-schema: BLOCK — output_schema_or_size_invalid
fabricated-source: BLOCK — citation_not_in_authorized_retrieval
sensitive-output: BLOCK — synthetic_secret_marker_detected
malformed-output: BLOCK — output_is_not_valid_json
```

## Hands-On Lab

1. Run each fixed scenario and identify which stage owns its decision.
2. Run the tests:

   ```bash
   cd code
   python3 -m unittest discover -s tests -v
   ```

3. Add a request whose UTF-8 byte length exceeds the limit using multi-byte
   characters. Confirm the pipeline blocks it before output parsing.
4. Add an allowed, benign response that includes ordinary punctuation and
   markup-like text. Confirm it remains allowed and is encoded for HTML.
5. Add a citation with the right identifier but from another tenant's retrieval
   list. Prove the trusted per-request retrieval set is selected before this
   pipeline runs; a string match alone does not establish access.

## Prove It

The tests cover an allowed response, HTML encoding, oversized input, unsupported
action, unexpected output field, fabricated citation, synthetic sensitive
marker, malformed JSON, Unicode normalization, and invalid request shape.
They assert both security outcomes and the allowed path so a guardrail cannot
quietly become a blanket denial.

The labeled fixtures include benign and attack cases with expected outcomes.
`evaluate()` reports deterministic per-stage passed, blocked, and skipped
counts, plus false positives (benign cases blocked), false negatives (attack
cases allowed), their rates, and any expected-outcome mismatches. Running
`python3 main.py` prints the scenario traces followed by this JSON report.
For the built-in fixtures, the expected result is 2 benign and 7 attack
cases, with 0 false positives, 0 false negatives, and no mismatches; render
passes 2 cases and is skipped for the 7 blocked cases.

Production evaluation should track each stage's block rate, false-positive rate,
latency, and failure reason by policy version. Evaluate each detector on a
versioned attack and benign corpus. Changes to thresholds or classifiers need
baseline comparisons and explicit rollback criteria (Phase 11).

## Use It

- Keep the order explicit: cheap structural and size checks before model or
  provider work; authorization before retrieval or tools; output validation
  before a result reaches a sink.
- Decide which failures fail closed. For sensitive actions and invalid
  structured output, continuing with a success-shaped fallback is unsafe.
- Pass the authenticated tenant's authorized retrieval set into provenance
  validation; never let the model provide its own trusted source list.
- Keep policy decisions separate from model confidence. Guardrails are not an
  authorization engine (Phase 02, Lesson 04; Phase 06, Lessons 01–02).
- Log bounded stage outcomes, policy version, and reason codes. Avoid raw
  prompts, secrets, and sensitive output in telemetry (Phase 12, Lesson 02).
- For each presentation or execution sink, apply context-specific controls:
  output encoding for HTML/SQL/shell (Phase 04, Lesson 01), schema validation,
  parameterized queries, and allowlisted tool dispatch.
- Monitor guardrail outages, timeouts, retries, and drift. A fallback that
  silently bypasses checks turns an availability event into a security bypass.

## Exercises

1. Add a per-stage latency budget and a fail-closed timeout result.
2. Add a versioned benign/attack fixture set and report false positives by
   request type.
3. Add tenant IDs to retrieved records and reject cross-tenant source IDs.
4. Add structured audit events with maximum event size and retention limits;
   verify sensitive values never appear in the event.

## What This Does Not Protect

The secret marker is a toy canary, not a general PII or secret detector. A
schema-valid answer can still be false or harmful. This lab's allowlist does
not authenticate a user, authorize a resource, prove a retrieval ACL, or defend
against all prompt injection. Real classifiers are probabilistic and can drift.
Use guardrails as defense in depth alongside deterministic authorization,
context-specific output handling, monitoring, and measured red-team evaluation.
