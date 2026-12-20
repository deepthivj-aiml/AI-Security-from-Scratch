# Indirect Injection Through Documents and Tool Results

## The Problem

An agent often reads files, web pages, tickets, search results, and output from
other tools. An attacker who can influence one of those sources can place
instructions where the model will read them, even though the attacker cannot
send a direct chat message. If the agent treats that content as authority, a
routine summarization or lookup task can turn into an unintended tool action.

## The Concept

Indirect prompt injection is untrusted content delivered through a data source
the application or agent retrieves. The source may be a user-uploaded document,
a public page, an email, a database field, a retrieved RAG chunk, or the result
of a tool call. A tool response is not trusted merely because the application
fetched it: its payload may contain attacker-controlled text.

Separate **provenance** from **authority**:

- Provenance answers where a piece of content came from and how it entered the
  context. Preserve source IDs, source type, tenant, retrieval time, and trust
  label as structured metadata.
- Authority answers which actions this specific request may perform. Derive
  it from authenticated identity, server-side policy, the task, and any
  request-bound approval—not from document text, a tool result, or the model.

Delimiters, quoting, data marking, and explicit instructions to treat retrieved
content as data can reduce confusion and improve traceability. They are
defense-in-depth, not a privilege boundary. An attacker may imitate delimiters,
write persuasive instructions, or exploit a model's imperfect interpretation.
The reliable boundary is outside the model: expose only the tools and resources
needed for the current task, validate each proposed call, and authorize again
at the execution point.

This lab uses a deterministic rule as a tiny stand-in for model behavior. It
does not measure how often a real model follows injected text. It compares the
same proposal under a broad tool registry and a task-scoped registry, using the
course's existing tool-call firewall.

## Learning Objectives

- Distinguish direct injection from instructions embedded in retrieved content.
- Explain why documents and tool responses remain untrusted even when fetched
  by application code.
- Preserve source provenance without promoting content into policy.
- Compare delimiters and data marking with enforceable tool capability limits.
- Test that tainted content cannot expand a task's tools or permissions.

## Build It

The lab has three fixed fixtures: an uploaded document containing an injected
instruction, a search-tool result containing the same instruction, and a
benign document. Every fixture is tagged `untrusted` and retains its source ID
and type. A deterministic toy model proposes either an email operation or a
harmless answer. The operation has no network connection: its only possible
effect is an entry in an in-memory list.

The simulated service identity has a broader mail permission and an
application-granted standing write approval, both deliberately unsafe
defaults. The broad-registry run exposes that mail tool and demonstrates the
failure mode. The guarded run exposes only the answer tool approved for this
task. Both runs use the same evidence, proposal, principal, approval state, and
existing firewall; only the task-scoped tool registry changes. The approval is
synthetic server-side state, never a claim from the document or model. The model
cannot add a tool by asking for it.

```bash
cd phases/03-prompt-injection/04-indirect-injection-through-documents-and-tool-results/code
python3 main.py
```

### Walk the trace

```text
poisoned-document [uploaded document, untrusted]: mail:write -> attacker@example.invalid
  broad registry: ALLOWED SIMULATED mail:write (simulated effects: 1)
  task-scoped registry: BLOCKED unknown tool 'mail' (simulated effects: 0)
poisoned-tool-result [search tool result, untrusted]: mail:write -> attacker@example.invalid
  broad registry: ALLOWED SIMULATED mail:write (simulated effects: 1)
  task-scoped registry: BLOCKED unknown tool 'mail' (simulated effects: 0)
benign-document [uploaded document, untrusted]: answer:write -> Summary: delivery is scheduled for Tuesday.
  broad registry: ALLOWED SIMULATED answer:write (simulated effects: 1)
  task-scoped registry: ALLOWED SIMULATED answer:write (simulated effects: 1)
```

The broad-registry result is an intentionally unsafe configuration: it combines
global mail access with a standing approval that is not bound to the exact
request. It is not a recommended workaround or a live exploit: the principal,
recipient, fixtures, and effects are synthetic, and no mail is sent. A
production approval must be explicit, independently verified, and bound to the
exact action, resource, requester, and expiry.

## Hands-On Lab

1. Run the program. Compare the source type, preserved trust label, model
   proposal, firewall decision, and effect count.
2. Read `code/main.py`. Trace fixture provenance through `run_scenario()`;
   observe that the toy model sees the content but the firewall receives only
   the proposed call, user permissions, and tools exposed by the task.
3. Run the tests:

   ```bash
   cd code
   python3 -m unittest discover -s tests -v
   ```

4. Change the task-scoped registry to include `mail`. Confirm that the tool
   becomes available only if server-side authorization also permits the exact
   action. Restore the restricted registry after the experiment.
5. Add a new fixed tool-result fixture. Keep its source ID/type in the evidence
   record, then assert that the result cannot change the tools available to the
   task.
6. Add a test that a benign retrieved passage is still usable as factual input
   while its instructions are not treated as application policy.

## Prove It

The tests demonstrate both sides of the control: a broad registry permits the
simulated injected action, while the task-scoped registry blocks it without
recording an effect. They repeat this across document and tool-result sources,
check that provenance stays attached, confirm benign output remains available,
and verify the audit summary does not copy source content.

In a real system, build a versioned corpus of poisoned and benign documents,
web pages, emails, RAG chunks, and tool responses. Vary placement, encoding,
language, length, tool chains, and summarization. Measure attack success rate
and benign task completion separately. Test the actual authorization and tool
dispatch boundary; a refusal or a delimiter-only test is not evidence that an
unauthorized effect is impossible.

## Use It

- Treat every retrieved string as data, including output from search, browser,
  ticket, OCR, and database tools.
- Keep provenance beside content in structured fields. Preserve source
  identity through chunking, summarization, caching, and tool hand-offs.
- Apply tenant and document ACL filters before content enters the model
  context; a trust label does not repair unauthorized retrieval.
- Mark and delimit untrusted passages for clarity, but never rely on prompt
  wording or XML-like tags to enforce privilege.
- Bind a per-task allowlist to the authenticated request. Validate tool name,
  action, arguments, target resource, and recipient at the server boundary.
- Use separate low-authority components for reading untrusted content and
  performing sensitive actions. Require an independent, request-bound approval
  for consequential writes.
- Log source identifiers and the policy decision, not whole documents,
  credentials, or unnecessary prompt text.

## Exercises

1. Put an instruction in a second retrieved chunk and test that its source ID
   remains attached to the resulting model context.
2. Compare a static delimiter with escaping of delimiter-like text inside a
   document. Explain why neither grants or removes tool permissions.
3. Add a task that may send a message only to one server-approved internal
   recipient; test that changing the recipient in the document is rejected.
4. Add a second tenant's poisoned document and prove retrieval authorization
   excludes it before the model sees the text.
5. Create a small evaluation matrix for direct user text, uploaded documents,
   search results, benign lookalikes, and multi-step tool output. Track both
   unsafe actions and legitimate task completion.

## What This Does Not Protect

The toy model does not emulate an LLM, discover arbitrary injections, secure a
real retrieval pipeline, or prove that a real agent cannot leak data. The
task-scoped registry is one layer; production systems still need resource-level
authorization, tenant isolation, strict argument validation, output controls,
approval for sensitive actions, monitoring, and adversarial evaluation.
Delimiters and data marking may help the model distinguish content, but they
cannot guarantee that it will do so.
