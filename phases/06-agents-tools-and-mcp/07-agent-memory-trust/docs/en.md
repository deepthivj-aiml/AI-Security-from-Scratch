# Agent Memory Trust

## The Problem

Long-lived agents persist summaries and tool results as memory. If every
memory string is reinserted as an instruction, an attacker can poison a future
session through one document, ticket, or web page. Tenant mixing can turn one
user's context into another user's memory leak.

## The Concept

Memory is a typed record, not an undifferentiated text blob. Instructions
come from pinned trusted policy. Observations retain source, tenant, trust,
and expiry metadata. When building an agent prompt, observations remain data;
they cannot replace the instruction channel.

## Build It

`code/main.py` keeps trusted pinned instructions and untrusted observations
separate. Reads filter by tenant and expiry. The effective policy returns
instructions only for records that are both the `instruction` kind and marked
trusted.

```bash
python3 code/main.py
```

## Prove It

```bash
cd code && python3 -m unittest discover -s tests
```

The tests prove that an injected “ignore instruction” observation cannot
become policy, another tenant's memory is excluded, expired entries are
removed, fake trusted-looking records fail, and evidence is hashed.

## Use It

Production systems version memory schemas, encrypt sensitive stores, scope keys
by user and tenant, enforce retention, and record provenance for every entry.
Revalidate trust every time memory is loaded, not only when it is written.

## Exercises

1. Add a signed write path for an operator-approved factual preference.
2. Add a per-entry deletion and retention proof.
3. Build a fixture where a model-generated summary tries to create a new policy.

## What This Does Not Protect

Separating channels does not prove an observation is true. A valid user may
store harmful or incorrect information, and a compromised pinned policy is
still authoritative. This in-memory demo does not provide encryption,
deletion proofs, or a distributed store.
