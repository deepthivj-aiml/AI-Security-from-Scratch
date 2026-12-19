# Time, Replay, Ordering, and Idempotency

> Prove a signed message is fresh and in order, and make a legitimate retry repeat the result—not the side effect.

**Type:** Build  
**Languages:** Python  
**Prerequisites:** [Rate Limits, Quotas, and Cost-Abuse Controls](../../05-rate-limits-quotas-and-cost-abuse-controls/docs/en.md)  
**Time:** ~75 minutes

## Learning Objectives

- Explain why a valid HMAC proves integrity and key possession but not freshness, uniqueness, or order.
- Build a signed event verifier with an audience, bounded timestamp window, one-time nonce, and per-stream sequence.
- Distinguish an invalid replay from an exact, legitimate retry identified by a scoped idempotency key.
- Test that concurrent duplicate deliveries or retries cannot perform a simulated side effect more than once.
- Describe the persistence and transaction guarantees needed beyond an in-memory teaching model.

## The Problem

A support service sends a signed event that says ticket `ticket-17` is resolved. A gateway accepts it and changes state. The sender does not receive the response because a network connection drops, so it sends the same event again. A queue can also redeliver after a worker crash. If the receiver treats every valid signature as a new command, the action can run twice.

There are two related but different hazards:

1. **Replay:** an already valid, authenticated message is captured and submitted again, perhaps to repeat a high-impact tool action.
2. **Unsafe retry:** a legitimate client retries because it cannot tell whether the first operation completed; the service repeats a side effect instead of returning the original result.

Messages can also arrive late, from the future according to a skewed clock, or out of sequence. A valid signature alone does not answer whether the request is still valid, is meant for this service, has already been accepted, or is newer than the state already applied.

## The Concept

### These mechanisms answer different questions

| Mechanism | Question answered | Duplicate behavior |
| --- | --- | --- |
| HMAC/signature | Were these exact signed bytes produced by a key holder and left unchanged? | Does not prevent replay |
| Timestamp window | Is the signed message recent enough for this receiver? | A duplicate can still arrive inside the window |
| Nonce or event ID | Has this sender-specific message identifier already been consumed? | Rejects a repeated one-time message |
| Sequence number | Is this event the next event for this stream or aggregate? | Rejects old sequence; detects gaps |
| Idempotency key | Is this the same logical operation being retried? | Returns the stored result without repeating work |

Replay protection usually rejects a duplicate. Idempotency usually accepts an
exact retry as a request for the already-computed result. A timestamp is not
a nonce: many messages share a timestamp, clocks can differ, and a captured
request can be replayed repeatedly while its timestamp remains fresh. A
sequence number is not idempotency either: it orders events but does not by
itself return the prior HTTP response for a retried operation.

### Sign the complete context

For a webhook or service-to-service command, authenticate the exact content
and its context. A signed envelope commonly binds:

- protocol version and key identifier;
- issuer and intended audience;
- tenant or principal scope, if relevant;
- HTTP method and canonical path, for signed HTTP requests;
- event ID, stream/aggregate ID, and sequence;
- timestamp and nonce;
- a digest of the exact body bytes.

The lab signs a deterministic JSON representation with HMAC-SHA256 and uses
`hmac.compare_digest` for verification, following [Integrity with Hashes and HMAC](../../01-integrity-hashes-and-hmac/docs/en.md).
Production senders and receivers must agree on canonicalization. For HTTP
webhooks, signing the exact raw body bytes plus required headers avoids
disagreement over whitespace, Unicode, duplicate JSON keys, or number
formatting. Include the audience so a signature for one service cannot be
replayed to another. Map a trusted key ID and issuer to the correct key; a
key rotation policy must define how long old keys remain valid.

### Bound time without trusting time alone

Use an authenticated UTC timestamp and a deliberately small, documented
skew window. Reject events too far in the past **or future**. A future
timestamp should not extend the replay window indefinitely. Synchronize
service clocks and monitor skew. Use wall-clock time for comparing an
absolute signed timestamp; use a monotonic clock for measuring elapsed
durations, timeouts, and local cache lifetimes.

The acceptable window is a policy tradeoff: too narrow rejects delayed
legitimate deliveries; too wide gives a captured signed message longer to
remain valid. Time checks reduce replay opportunity but do not replace a
nonce/event-ID store. The replay marker must remain available for the full
period in which the signed request could still pass freshness checks.

### Consume identity and sequence atomically

After validating structure, signature, audience, and timestamp, atomically
claim a unique `(issuer, nonce)` and advance the `(issuer, stream)` sequence.
The uniqueness claim and sequence update must share one transaction or
atomic operation. If two replicas check a local set independently, both can
accept the same event. Keep replay state in a shared durable store and expire
nonce records only after their acceptance window ends.

Sequence numbers are scoped to a stream or aggregate—not globally. If the
next expected sequence is 7 and sequence 9 arrives, do not apply 9 and later
let sequence 8 rewind state. Return a gap, buffer 9, or request redelivery
according to the system's delivery contract. This lab leaves the nonce
unconsumed on a gap so the same signed event can be retried after sequence 8
is accepted. Persist inbox state and sequence advancement together with the
business update in a real event consumer.

### Make retries safe with idempotency

The caller creates one random idempotency key for one logical operation and
reuses it only when retrying that operation. The server scopes the key to
the authenticated tenant/principal and stores a fingerprint of all
side-effect-relevant request fields. On first use, it executes and records
the result. An exact duplicate returns that stored result. The same key with
a changed action, resource, tenant, or body returns a conflict; it must not
silently become a new operation.

The idempotency record and the side effect must be committed atomically. A
database transaction can insert a unique `(scope, key)`, apply a local state
change, and store the response together. For an external payment/model/tool
provider, pass a stable downstream idempotency key or use a transactional
outbox/inbox and reconciliation. A crash after an external side effect but
before saving the response is otherwise ambiguous. Define an in-progress
state, lease/recovery behavior, and retention at least as long as clients,
queues, and providers may retry. Revalidate authentication and authorization
before returning a cached response; a key must not cross principals or
tenants.

“Exactly once” is not a network delivery guarantee. Networks and queues
typically deliver at least once. The practical goal is **at-most-once
side-effect execution per scoped operation key**, with a durable result that
lets the caller safely retry.

## Build It

`code/main.py` implements two deliberately distinct paths:

- `ReplayProtector` verifies a signed event's structure, signature,
  audience, time window, one-time nonce, and per-stream sequence. It performs
  the nonce and sequence state change under one lock.
- `IdempotencyStore` fingerprints a canonical request, scopes the key, rejects
  key reuse with changed input, and returns a saved response for an exact
  retry.
- `run_scenario(name)` runs only fixed synthetic events and operations. The
  lesson-only HMAC key is not a credential and must never be reused.

The sequence-gap scenario demonstrates that a gap is detected without
consuming the missing event's nonce. The concurrent retry scenarios test
single-process atomicity; they do not prove cross-process durability.

## Hands-On Lab

**Scenario.** A synthetic webhook sender signs ticket events for the
`ai-gateway`. The receiver accepts only a recent message for its audience,
consumes each sender nonce once, and advances a sequence per ticket stream.
A separate API operation uses a scoped idempotency key to make a client
retry safe.

**In the browser:** Open the **Time, replay, and idempotency playground** and
run each fixed scenario. Before running, predict whether a duplicate should
be rejected or should receive a saved result:

| Scenario | Expected result |
| --- | --- |
| Fresh event | Signature, audience, freshness, nonce, and sequence all pass |
| Exact replay | First event is accepted; the second is rejected as a reused nonce |
| Stale/future event | A valid signature does not excuse a timestamp outside the skew window |
| Sequence gap | Sequence 2 is held; sequence 1 is accepted; sequence 2 can then be retried |
| Idempotent retry | Both calls receive the same stored response; the simulated effect runs once |
| Key conflict | Reusing a key for changed request content is rejected |
| Concurrent retry | Multiple workers race, but only one simulated effect executes |

The animated stages use the same Python verifier/store as the command-line
lab. No network request, webhook, model, or tool is invoked.

**In the terminal:** Run from the repository root:

```bash
python3 phases/02-security-foundations/06-time-replay-ordering-and-idempotency/code/main.py
```

The valid event succeeds once; its exact redelivery is rejected:

```output
[
  {
    "attempt": 1,
    "outcome": "accepted",
    "reason": "accepted",
    "trace": {
      "structure": "passed",
      "signature": "passed",
      "audience": "passed",
      "freshness": "passed",
      "nonce": "passed",
      "ordering": "passed"
    }
  },
  {
    "attempt": 2,
    "outcome": "denied",
    "reason": "nonce_replay",
    "trace": {
      "structure": "passed",
      "signature": "passed",
      "audience": "passed",
      "freshness": "passed",
      "nonce": "blocked",
      "ordering": "skipped"
    }
  }
]
```

Run the focused tests:

```bash
python3 -m unittest discover -s phases/02-security-foundations/06-time-replay-ordering-and-idempotency/code/tests
```

Then compare `run_scenario("replay-event")` with
`run_scenario("idempotent-retry")`. Explain why one reports
`nonce_replay` while the other returns `prior_result_returned`.

**Deliverable:** a threat/control table for one webhook or agent tool action:
signed fields, accepted skew, nonce scope and retention, ordering stream,
idempotency scope/key lifetime, conflict response, and crash recovery. Mark
production decisions as assumptions until measured or agreed.

## Prove It

```bash
cd phases/02-security-foundations/06-time-replay-ordering-and-idempotency/code
python3 -m unittest discover -s tests
```

Tests cover valid and tampered signatures, wrong audience, past and future
timestamps, malformed input, nonce replay, sequence gaps and rollback,
concurrent duplicate delivery, exact idempotent retry, changed-request key
conflict, scope separation, canonical object-key order, and concurrent
idempotent execution.

## Use It

- Authenticate before treating a timestamp, nonce, sequence, or key as trusted. Bind every field that changes the operation into the signature or request fingerprint.
- Keep timestamp validation, nonce consumption, sequence advancement, and the business update in durable shared state; test replica races and database failover.
- Use a nonce/event-ID replay guard for one-time signed messages, and a separate idempotency key for a caller's retryable operation. Do not substitute one for the other.
- Scope idempotency by verified tenant/principal and operation; bind action, resource, and canonical body. Return a conflict for a changed request under an existing key.
- Commit the effect and saved response atomically. Use downstream provider idempotency or an outbox/inbox when the effect crosses a service boundary.
- Choose nonce and idempotency retention based on maximum timestamp skew, queue redelivery, client retry, and provider retry windows. Expiry that is too short reopens duplicate work.
- Define sequence-gap behavior explicitly: buffer, retry, or quarantine. Do not silently skip a gap or apply an old event over newer state.
- For agent tools, bind approval receipts and stable idempotency keys to the exact principal, tenant, action, resource, and payload. See [Request-Bound Approvals](../../../06-agents-tools-and-mcp/02-request-bound-approvals/docs/en.md) and [Bounded Loops and Idempotency](../../../06-agents-tools-and-mcp/06-bounded-loops-and-idempotency/docs/en.md).
- Monitor clock skew, signature failures, replay denials, sequence gaps, idempotency conflicts, stale in-progress records, and duplicate provider outcomes without logging secrets or unnecessary payloads.

## Exercises

1. Use SQLite transactions and a unique constraint to persist nonce consumption and sequence advancement across processes.
2. Add a transactional inbox that applies an event and stores its result atomically; simulate a worker crash before and after commit.
3. Implement an in-progress idempotency record with a bounded lease and recovery path. Explain what happens if the external provider completed but the worker timed out.
4. Add key IDs and rotation: accept the active key and a short overlap key, then prove a retired key is rejected.
5. Add a bounded reorder buffer for a sequence gap; cap its size and age, and test that a permanently missing event does not block a stream forever.
6. Define a privacy-safe audit record that can show why a request was rejected without storing its secret, signature key, or full body.

## What This Does Not Protect

This lab uses one in-memory process, one synthetic shared HMAC key, and a
Python-specific canonical JSON encoding. Its lock does not coordinate
multiple processes, its nonce/sequence state is lost on restart, and its
idempotency operation cannot atomically commit a real external side effect.
Production systems need durable shared transactions, key management and
rotation, a cross-language signing contract, bounded state retention, and
reconciliation for ambiguous provider outcomes. Freshness and deduplication
also do not prove that the original action was authorized or safe.
