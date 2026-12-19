# Cross-Agent Delegation

## The Problem

One agent often asks another agent to continue a task. Copying all of the
parent token into the message creates privilege amplification, loses the
origin user, and removes a hop budget. A malicious or confused downstream
agent can then act as a different principal.

## The Concept

Delegation is attenuation, never elevation. The downstream agent receives the
intersection of parent scopes and requested scopes, the original user and
tenant, a maximum remaining hop policy, and an integrity-protected target.

## Build It

`code/main.py` produces and verifies a small delegation receipt. It preserves
the origin identity, binds the target and hop count, and intersects the
requested scopes with the parent authority.

```bash
python3 code/main.py
```

## Prove It

```bash
cd code && python3 -m unittest discover -s tests
```

The tests prove that delegation cannot add scope, requires a registered
target, rejects wrong-agent use, enforces hop limits, and detects tampered
scope, tenant, and signing key data.

## Use It

Production delegation uses short-lived signed tokens from a trusted issuer.
Each receiving tool must recheck the original tenant, user, resource, scope,
and hop budget. Log the delegation chain without copying credentials.

## Exercises

1. Add a maximum cost or tool-count budget to the receipt.
2. Add a mandatory reason and incident trace identifier.
3. Explain how an unregistered receiver changes the trust model.

## What This Does Not Protect

The demo uses a keyed hash for teaching and does not implement public-key
rotation, key compromise recovery, revocation, or distributed replay control.
A valid delegated task can still be semantically harmful.
