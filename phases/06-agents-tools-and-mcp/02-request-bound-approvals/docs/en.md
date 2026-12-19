# Request-Bound Approvals

## The Problem

An approval prompt that says “Allow tool use?” is not enough. A reviewed
operation can be changed after approval, replayed, or attached to a different
user. The approval is useful only if it proves exactly what a trusted approver
authorized.

## The Concept

Canonicalize the complete call, hash it, and sign the hash with an
application-owned key. The receipt also carries the approver, expiry, and a
one-time nonce. Verification is outside the model and happens immediately
before dispatch.

| Property | Mechanism |
| --- | --- |
| Exact request | HMAC of all canonical call fields |
| Limited lifetime | Server-owned expiry check |
| Single use | Consumed nonce stored by the application |
| Verifiable origin | Constant-time signature comparison |
| Tenant safety | Tenant is part of the canonical call |
| Cross-process replay | SQLite primary-key insertion |

## Build It

`code/main.py` keeps `Call` data and `Approval` data in separate types. The
application signs a canonical JSON request. The verifier rejects expiry,
replay, a changed request, or an invalid signature before the tool runs.
`ApprovalStore` demonstrates durable one-time semantics with a SQLite primary
key, so another process cannot reuse the same nonce.

```bash
python3 code/main.py
```

The demo uses a synthetic refund call. A real deployment obtains the signing
key from a secret manager, uses an application clock, and shares the durable
consumed-nonce store across all dispatch workers.

## Prove It

```bash
cd code && python3 -m unittest discover -s tests
```

The tests prove that only the exact call can use a receipt, that a changed
amount or tenant cannot, that every identity field is bound, and that expiry,
forgery, replay, and cross-process reuse are denied. An invalid attempt does
not consume the nonce before a later valid use.

## Use It

This pattern is used for signed webhooks, authorization tokens, request
signing, and approval workflows. Add a user session, tenant, tool version, and
idempotency key if they affect the operation. Bind the body bytes or a hash of
the exact body when content is large.

## Exercises

1. Add a resource owner check and prove that a valid receipt for one record cannot authorize another.
2. Add a clock-skew policy without accepting receipts indefinitely.
3. Replace SQLite with a multi-region transactional store and define cleanup.

## What This Does Not Protect

An approval receipt cannot decide whether the approver understood the request.
SQLite proves atomic use in one machine-local database. A multi-region service
still needs a shared transactional store and a partition policy. A compromise
of the signing key defeats the receipts.
