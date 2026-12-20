# Audit Evidence for Agent Tool Actions

> Record the minimum evidence needed to explain a tool decision without turning the audit log into a prompt archive.

## The Problem

When an agent action is questioned, teams need to know which principal requested
it, what tool and resource were involved, whether policy allowed it, and
whether an approval was used. Logging only “the model did it” is not enough.
Logging every prompt, retrieved document, credential, and tool response can
create a second sensitive-data store with unbounded retention.

## The Concept

Build evidence around the **decision and action**, not a transcript. A useful
event links a timestamp, authenticated principal, tool, action, stable resource
identifier, policy decision, approval receipt identifier, and outcome code.
Exclude raw prompts, secrets, and free-form model responses by default.

| Evidence field | Why retain it | Avoid |
|---|---|---|
| Principal and tenant-scoped resource ID | Attribute the decision and scope | User-supplied identity strings |
| Tool, action, decision, result code | Reconstruct the control outcome | Full tool arguments or response bodies |
| Approval receipt ID | Trace a separate approval record | Approval secrets or reusable tokens |
| Timestamp and sequence | Order events and detect gaps | Treating a client timestamp as trusted time |

The lab uses a bounded in-memory ledger and a SHA-256 hash chain. The byte and
event limits prevent unbounded growth; the chain detects edits within this
local sample. A hash chain is **tamper-evident, not tamper-proof**: an attacker
who can rewrite the whole ledger can recompute it. Production systems need
append-only storage or an externally anchored signature, access controls,
retention/deletion rules, and monitored export.

## Learning Objectives

- Select action evidence that supports attribution and decision review.
- Bound record size and ledger event count.
- Verify sequence and hash-chain integrity.
- Explain privacy and trust limits of local audit evidence.

## Build It

From the lesson directory:

```bash
python3 code/main.py
```

Each event carries only fixed metadata. An `approval_id` is an opaque reference,
not an approval credential. No model output, prompt text, secrets, or live tools
are involved.

The ledger rejects unexpected fields instead of accidentally retaining them:

```python
if not isinstance(evidence, dict) or set(evidence) != FIELDS:
    raise ValueError("evidence must contain only the required metadata fields")
```

It also rejects records beyond the configured byte or event limits before
appending them.

## Prove It

```bash
cd code
python3 -m unittest discover -s tests -v
```

Tests verify valid chaining, tamper detection, rejection of raw prompt fields,
record-size limits, event-count limits, and invalid decisions. The chain is
checked from a known genesis value and recomputed in order.

## Use It

- Generate principal, tenant, request, and resource identifiers from trusted
  application context, not from model text.
- Record policy version and a stable decision ID in a production schema.
- Store approval receipts separately; log only a non-secret identifier.
- Bound fields, event count, retention, and export volume.
- Restrict who can read, alter, export, and delete records.
- Anchor chain heads outside the writable log and alert on sequence gaps.
- Redact by data classification before serialization; never assume hashing
  arbitrary user text makes it safe to store.

## Exercises

1. Include tenant ID and policy version; test that a cross-tenant record is
   rejected by a verifier.
2. Export a signed chain head to a separate trust domain and test a broken
   sequence.
3. Define a retention policy and show how deletion is recorded without
   retaining the deleted sensitive content.

## What This Does Not Protect

The in-memory sample is not durable, authenticated, confidential, or
distributed. A hash chain alone cannot prove who created an event, prevent
whole-log replacement, or establish that a recorded decision was correct.
Timestamps and identifiers are trusted inputs in this exercise. Production
audit systems need a trust anchor, controlled writers, privacy review, and
independent authorization tests.
