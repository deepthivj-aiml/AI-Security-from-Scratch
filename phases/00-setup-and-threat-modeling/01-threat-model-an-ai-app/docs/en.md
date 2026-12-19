# Threat Model an AI App

## Learning Objectives

- Map the components and data flows of a small AI feature.
- Identify where a request crosses a trust boundary.
- Turn the generated STRIDE findings into controls you can verify.

## The Problem
An LLM app can put trusted instructions and untrusted input (users, tickets, web pages, tool results) into the same context window. Start by mapping what crosses into that context and which privileged actions can follow.

## The Concept

The support app reads customer messages and tickets, uses a knowledge base, and can propose a refund. A **trust boundary** is where control over data or privilege changes. STRIDE is a way of asking what can go wrong at each boundary.

| Flow | Why it matters | Example control |
| --- | --- | --- |
| Ticket → model | Stored customer text is not a trusted instruction. | Give the component reading tickets no write-capable tools. |
| Model → refund API | A proposed action is not an authorization decision. | Authorize the caller and require approval for refunds. |
| App → customer | The reply leaves the app's trust boundary. | Return only data the current customer is authorized to see. |

## Build It
`code/main.py` models the support app with a list of components and their connections. It works in three steps:

1. Each **component** gets a kind (`user`, `llm`, `tool`, `datastore`, `api`) and a trust level.
2. `boundary_crossings` finds every **flow** where data changes trust level.
3. `threat_model` attaches **STRIDE** threats based on the destination: untrusted data entering an LLM leads to tampering (prompt injection), and LLM output reaching a tool leads to elevation of privilege.

From this lesson's directory:

```bash
python3 code/main.py
```

## Hands-On Lab

**Scenario.** Product wants the support agent to fetch web pages that
customers paste into chat ("read this help article for me"). Threat-model the
change *before* it ships, using the code as your diagram.

**Step 1: Baseline.**

```bash
cd phases/00-setup-and-threat-modeling/01-threat-model-an-ai-app/code
python3 main.py
```

```text
| STRIDE | Flow | Data | Threat |
|---|---|---|---|
| Spoofing | customer → app | chat message | customer identity or content is not verified |
| Denial of service | customer → app | chat message | Unbounded requests drive up cost or latency |
| Spoofing | ticket → llm | ticket text | ticket identity or content is not verified |
| Tampering | ticket → llm | ticket text | Prompt injection changes model instructions |
| Spoofing | llm → refund_api | proposed refund | llm identity or content is not verified |
| Elevation of privilege | llm → refund_api | proposed refund | Model-proposed call runs with more rights than the user |
| Repudiation | llm → refund_api | proposed refund | Action taken with no record of who approved it |
| Information disclosure | app → customer | answer | Sensitive data leaks in the response |
```

Note that `kb → app` and `app → llm` produce no rows: both sides are equally
trusted, so they are outside this heuristic (see "What This Does Not Protect").

**Step 2: Model the new feature.** Save as `lab_web_fetch.py` next to `main.py`:

```python
from main import SUPPORT_AGENT, Component, Flow, threat_model, to_markdown

components, flows = SUPPORT_AGENT
components = components + [Component("web_page", "datastore", "untrusted"),
                           Component("web_fetch", "tool", "trusted")]
flows = flows + [Flow("llm", "web_fetch", "URL to fetch"),
                 Flow("web_page", "llm", "fetched page text")]
rows = threat_model(components, flows)
print(to_markdown([r for r in rows if "web" in r[1].src + r[1].dst]))
```

```text
| Spoofing | llm → web_fetch | URL to fetch | llm identity or content is not verified |
| Elevation of privilege | llm → web_fetch | URL to fetch | Model-proposed call runs with more rights than the user |
| Repudiation | llm → web_fetch | URL to fetch | Action taken with no record of who approved it |
| Spoofing | web_page → llm | fetched page text | web_page identity or content is not verified |
| Tampering | web_page → llm | fetched page text | Prompt injection changes model instructions |
```

**Step 3: Find what the generator missed.** The table says nothing about
**SSRF**: the model chooses the URL, so a poisoned ticket can make
`web_fetch` request `http://169.254.169.254/` (cloud credentials) or an
internal admin page. The generator only knows the threat kinds in
`THREATS_BY_KIND`. Add an SSRF entry for tools that take URLs, or record it
manually. Lesson 05 builds the egress guard that controls it.

**Step 4: Break the trust model, watch tests catch it.** In `SUPPORT_AGENT`,
change the LLM to `Component("llm", "llm", "trusted")` and run the tests:
`test_llm_to_tool_flags_privilege_escalation` fails because `llm → refund_api`
no longer crosses a boundary and the privilege-escalation row silently
disappears. Treating model output as trusted is the single most common AI
threat-modeling mistake. Revert.

**Step 5: Turn rows into owned controls.** For each new row, write: control,
owner, and the test that would fail without it. Example:
`EoP llm → web_fetch | egress allowlist + no credentials on fetch worker | agent-platform | test_metadata_ip_denied`.

**Deliverable.** The updated table, one manually added threat the generator
missed (SSRF), and a control/owner/test line for each new row. These IDs feed
lesson 03 (framework mapping) and lesson 06 (decision records).

## Prove It
```bash
cd code && python3 -m unittest discover -s tests
```
The tests check that flows within one trust level are ignored, that the ticket → LLM flow is flagged as injection, and that the LLM → refund flow is flagged as privilege escalation.

## Use It
Real teams do the same thing with data-flow diagrams and tools like OWASP Threat Dragon or Microsoft Threat Modeling Tool. Map findings to resources such as the OWASP Top 10 for LLM Applications and MITRE ATLAS where useful. Give each finding a control, an owner, and a way to verify the control.

## Exercises

1. Add a read-only order lookup to the diagram. Identify which service owns the decision about which order the caller can see.
2. Add an audit log as a data store. Decide which fields are useful for reviewing a refund and which should stay out of the log.
3. Pick a row from the demo and write one allowed case and one denied case that you would turn into tests.

## What This Does Not Protect
A generated table is a starting point, not a review. The demo compares three broad trust levels. Two services with the same level can still be separated by authentication or tenant boundaries. Review those connections manually, and update the model whenever you add a tool or data source.
