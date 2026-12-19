# Detect Suspicious AI Tool Traces

## The Problem

Agents can generate many normal actions and a few highly meaningful denials.
A flat count of tool calls hides both patterns. Detection needs normalized,
trusted fields and rules that show investigators why an alert fired without
copying prompts or secrets into the security platform.

## The Concept

The trusted application logs the decision **after policy**, not just the
model's proposal. Each event records time, user, tenant, tool, action,
outcome, and sensitivity. A detection can then:

1. reject unexpected audit fields and enum values;
2. score repeated high-risk denials;
3. find bursts inside a bounded time window;
4. publish a small evidence object keyed by a stable event hash.

## Build It

`code/main.py` implements three explainable rules:

- `HIGH_RISK_DENIAL`: denied operation marked high sensitivity;
- `DENIAL_BURST`: three denials by one user in 60 seconds;
- `CROSS_TOOL_BURST`: denials across two tools from one user.

The demo uses synthetic audit rows and never includes raw arguments, prompts,
or model content in its evidence.

```bash
python3 code/main.py
```

## Prove It

```bash
cd code && python3 -m unittest discover -s tests
```

The tests prove that benign work stays low, repeated denied sensitive actions
alert, denials outside the window do not form a burst, and unexpected event
fields fail closed. They also prove that evidence omits the user and raw data.

## Use It

A production event pipeline sends these records to a SIEM or data lake after
strict schema validation. Write alert tests as fixtures, evaluate noise per
tenant, and pair every detection with an owner and a response step.

## Exercises

1. Add a rule for a new tool being used immediately after an authentication change.
2. Add per-tenant suppression and show how it can hide a multi-user attack.
3. Design a redacted audit view that still supports incident reconstruction.

## What This Does Not Protect

The rules need a trustworthy event source and synchronized clocks. An actor
can avoid a simple fixed window by slowing the attack. Detection is a signal,
not an access-control boundary, and a low score is not evidence that the
system is safe.
