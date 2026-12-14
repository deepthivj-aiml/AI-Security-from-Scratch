# Threat Model an AI App

## The Problem
An LLM app puts trusted input (your code, your system prompt) and untrusted input (users, tickets, web pages, tool results) into the same context window. You can't defend what you haven't mapped. Most AI incidents begin at a trust boundary nobody drew.

## Build It
`code/main.py` models a support agent that reads tickets, searches a knowledge base and can call a refund API. It works in three steps:

1. Each **component** gets a kind (`user`, `llm`, `tool`, `datastore`, `api`) and a trust level.
2. `boundary_crossings` finds every **flow** where data changes trust level.
3. `threat_model` attaches **STRIDE** threats based on the destination: untrusted data entering an LLM leads to tampering (prompt injection), and LLM output reaching a tool leads to elevation of privilege.

```bash
python3 code/main.py
```

## Prove It
```bash
cd code && python3 -m unittest discover -s tests
```
The tests check that flows within one trust level are ignored, that the ticket → LLM flow is flagged as injection, and that the LLM → refund flow is flagged as privilege escalation.

## Use It
Real teams do the same thing with data-flow diagrams and tools like OWASP Threat Dragon or Microsoft Threat Modeling Tool. Then they map rows to the OWASP Top 10 for LLM Applications and MITRE ATLAS. Each row should name the control and the lesson in this course that builds it.

## What This Does Not Protect
A generated table is a starting point, not a review. It misses business-logic abuse, insider threats and anything you left off the diagram. Update the model whenever you add a tool or data source.
