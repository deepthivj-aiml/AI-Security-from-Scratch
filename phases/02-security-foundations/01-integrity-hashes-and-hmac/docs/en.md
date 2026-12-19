# Integrity with Hashes and HMAC

## The Problem
Model weights, datasets and prompts are files that someone downloads. A SHA-256 published *next to* the file proves nothing if an attacker can replace both. Downloaded artifacts are one of the main ways a backdoored model reaches production.

## The Concept

A hash proves that bytes are unchanged relative to a trusted digest. It does
not prove who produced them. An HMAC combines the exact canonical manifest
with a secret key, so a public attacker cannot replace both the artifact and
its integrity claim.

## Build It
`code/main.py` does three things:
- shows the **naive scheme** (file + hash side by side) accepting an attacker's swap
- signs a JSON **manifest** (name, version, sha256) with **HMAC-SHA256**, using canonical JSON so key order doesn't matter
- verifies with `hmac.compare_digest`, a constant-time comparison, and checks the weights against the signed hash

```bash
python3 code/main.py
```

## Prove It
```bash
cd code && python3 -m unittest discover -s tests
```
The tests show that a genuine artifact passes. They also show that swapped weights, a forged manifest and a wrong key all fail.

## Use It
HMAC needs a shared secret, so it works inside one organization, for example between a CI pipeline and a model server. For public distribution, use asymmetric signatures such as Sigstore/cosign or GPG, plus a pinned hash in your lockfile. Phase 10 builds on this lesson.

## Exercises

1. Add a maximum approved version so an older valid signature cannot roll back.
2. Rotate the key and show how the old key is rejected.
3. Compare when HMAC is enough and when public-key signing is required.

## What This Does Not Protect
A key leak defeats the scheme completely. A signature proves *who* published an artifact, not that its contents are safe; a signed model can still be poisoned. It doesn't stop rollback to an older signed version unless you also check the version.
