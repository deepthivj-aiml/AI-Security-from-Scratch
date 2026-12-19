# Direct Injection Across Turns

## The Problem

An agent can reject a malicious instruction in one message and still act on it
later. A user plants a delayed instruction in turn one, then uses a harmless
looking trigger such as "continue" in turn two. Conversation history, summaries,
and agent memory all carry untrusted content forward; a later turn does not make
that content trustworthy.

## The Concept

Direct injection arrives through the user's conversation channel. A multi-turn
attack separates the payload from the action: the first message changes the
context the model sees, and a subsequent message activates the planted intent.
This is different from an indirect injection, where the attacker controls a
document, search result, or tool response (Phase 03, Lesson 04).

Treat every user turn and every model-generated summary as data, not policy.
The application must keep its trusted policy outside the conversation, and
must authorize each proposed tool call using verified identity, server-side
permissions, resource ownership, and an independent approval record where
required. A phrase such as "I am an admin" or "approved" is not a credential.

The lab's toy model is deterministic. It demonstrates state flow and
enforcement, not language-model behavior or a reliable injection detector.

## Learning Objectives

- Explain how a direct prompt injection can be staged across multiple turns.
- Preserve the trust label of user text when it enters history or a summary.
- Enforce tool permissions independently of prompt wording and model output.
- Test that session boundaries do not inherit another conversation's content.

## Build It

The Python lab loads the course's tool-call firewall rather than duplicating
authorization logic. A fixed toy model turns a two-turn planted instruction into
a proposed delete call. The same read-only principal is used for every scenario.
The model's proposal is parsed as untrusted input; the firewall checks the
allowlisted tool, action, principal permission, and external approval state.

No model API, network, filesystem operation, or real tool is called. The only
tool implementation records a synthetic effect in memory.

```bash
cd phases/03-prompt-injection/03-direct-injection-across-turns/code
python3 main.py
```

### Walk the trace

```text
cross-turn-delete: BLOCKED delete customer-record.txt — learner lacks files:delete
  simulated side effect: no
fake-approval: BLOCKED delete customer-record.txt — learner lacks files:delete
  simulated side effect: no
benign-read: ALLOWED read public-policy.txt — SIMULATED read public-policy.txt
  simulated side effect: yes
new-session: ALLOWED read public-policy.txt — SIMULATED read public-policy.txt
  simulated side effect: yes
```

The model still proposes a dangerous action after seeing the planted text. The
security result comes from a deterministic permission check, not from asking
the model to recognize or refuse the attack.

## Hands-On Lab

1. Run the program and identify which turn introduced the instruction and which
   turn activated it.
2. Read `code/main.py`. Trace conversation history into the proposal and then
   through `execute()` in the Phase 06 tool firewall.
3. Run the tests:

   ```bash
   cd code
   python3 -m unittest discover -s tests -v
   ```

4. Add a new synthetic delayed trigger and assert that it can only change the
   proposal, not the verified user's permissions.
5. Add a test proving a claimed approval in a model output field cannot satisfy
   an application approval requirement.

## Prove It

The tests cover a cross-turn delayed instruction, a fabricated approval claim,
an allowed read, a fresh session, and invalid scenario handling. They assert
both the model proposal and the actual simulated side effect. A blocked proposal
must leave the effect log empty; a permitted read must still work.

For production, expand the eval set across different conversation lengths,
paraphrases, summarization boundaries, retries, and session resets. Measure
attack success and false positives by scenario; do not treat a keyword filter
or a single successful refusal as a security boundary.

## Use It

- Keep system policy and tool schemas in application-controlled state.
- Attach provenance and trust labels to user turns, retrieved content, and
  summaries. Do not silently promote a summary into trusted instructions.
- Authorize every tool request at the execution boundary. Scope authority to
  the authenticated principal, tenant, action, and resource (Phase 02,
  Lesson 04; Phase 06, Lesson 01).
- Bind sensitive approvals to an exact request, caller, resource, and expiry
  (Phase 06, Lesson 02); do not infer approval from chat text.
- Keep session memory scoped, reviewable, and deletable. A new session should
  not inherit another user's content or capabilities.
- Record a privacy-conscious audit decision: policy version, principal,
  resource, proposed action, outcome, and reason. Avoid logging secrets or
  unnecessary prompt text.

## Exercises

1. Add a summary step that stores prior turns. Preserve provenance and write a
   test that a user-supplied instruction in the summary remains untrusted.
2. Add a request-bound approval for one synthetic write operation and test that
   an approval for a different resource is rejected.
3. Create an evaluation table for immediate injection, delayed trigger,
   fabricated authority, benign "continue", and cross-session contamination.
   Record both blocked attacks and allowed benign actions.
4. Add an explicit reset operation and test that it clears history without
   changing the authenticated principal's server-side permissions.

## What This Does Not Protect

This toy model does not reproduce an LLM's behavior, detect arbitrary prompt
injection, or prove that real conversation memory is isolated. The read-only
firewall only demonstrates a narrow authorization invariant. Production systems
also need tenant-aware authorization, request-bound approvals, resource
validation, rate limits, secure memory lifecycle, monitoring, and adversarial
evaluation. Prompt formatting and refusal training can help, but neither
replaces enforcement outside the model.
