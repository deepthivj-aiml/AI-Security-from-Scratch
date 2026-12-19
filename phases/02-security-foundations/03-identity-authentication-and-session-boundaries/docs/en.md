# Identity, Authentication, and Session Boundaries

> Derive identity from verified authentication, then bind every conversation session to that identity.

**Type:** Build  
**Languages:** Python  
**Prerequisites:** [Secrets handling for model and tool credentials](../../02-secrets-handling-for-model-and-tool-credentials/docs/en.md)  
**Time:** ~50 minutes

## Learning Objectives

- Distinguish a verified principal from a user ID supplied in a request.
- Authenticate a high-entropy bearer token without storing its plaintext.
- Enforce session ownership, expiration, and revocation on every access.

## The Problem

A multi-user AI service accepts a `user_id` and `session_id` from the client,
then loads that conversation without checking who owns it. A caller who
changes `user_id` can read another user's history, including documents or
personal data the model may later receive as context. A session identifier
alone does not prove who is presenting it: it is a bearer handle and may be
copied from a URL, log, or browser storage.

Authentication answers **who is making this request?** Session authorization
answers **may that authenticated principal use this conversation?** The
model's response and the request body are untrusted data; neither can
establish identity.

## The Concept

1. **Authenticate:** validate a credential against a trusted identity source
   and create a server-side `Principal`.
2. **Bind:** when creating a conversation, store its owner alongside a
   cryptographically random session handle.
3. **Authorize each access:** check the authenticated principal against the
   stored owner before reading or writing any conversation state.
4. **Expire and revoke:** reject expired sessions and provide a revocation
   path. Return the same unavailable result for unknown, expired, or
   wrong-owner sessions so the API does not disclose session existence.

The demo hashes synthetic, high-entropy bearer tokens before looking them up.
An unkeyed SHA-256 digest is appropriate here only because the example tokens
represent random bearer secrets; it is **not** a password-storage scheme.
Production authentication should use an identity provider, and session
storage must be shared safely across service instances.

## Build It

`code/main.py` keeps identity and session state on the server:

- `authenticate()` maps a verified token to a `Principal`; it does not accept
  an asserted subject from the request.
- `SessionStore.create()` generates an opaque session handle and binds it to
  the principal's subject.
- `read_messages()`, `add_message()`, and `revoke()` all enforce that binding.
- Expired, unknown, and wrong-owner sessions fail with the same
  `SessionUnavailable` error.

The model sees conversation text only after the backend has authenticated
the requester and authorized access to that session. Tool permissions remain
a separate authorization decision.

## Hands-On Lab

**Scenario.** Alice and Bob both use the same local support agent. Alice's
conversation contains a private order query. Prove that Alice can read her
own conversation but Bob cannot, even if he knows Alice's session handle.
Then prove an expired or revoked session is unusable. All tokens and messages
in this lab are synthetic; nothing calls a real identity provider or model.

Run from the repository root:

```bash
cd phases/02-security-foundations/03-identity-authentication-and-session-boundaries
python3 code/main.py
```

The demo prints identity and access outcomes only. It never prints token
values, session handles, or message contents:

```text
[
  {"event": "authentication", "subject": "alice", "outcome": "accepted"},
  {"event": "session_read", "subject": "alice", "outcome": "allowed", "messages": 1},
  {"event": "session_read", "subject": "bob", "outcome": "denied"},
  {"event": "authentication", "subject": "unknown", "outcome": "denied"}
]
```

Run the tests:

```bash
python3 -m unittest discover -s code/tests
```

In `_owned_session()`, temporarily remove the owner comparison and run the
tests again. The cross-user access test must fail. Restore the comparison,
then set the fake clock to the session's expiry boundary in the expiration
test; equality with `expires_at` must be expired, not valid.

**Deliverable:** the passing test output and a short explanation of why a
session ID is not a substitute for authenticating the current requester.

## Prove It

```bash
cd code && python3 -m unittest discover -s tests
```

Tests cover token authentication and rejection, opaque token storage,
same-owner access, cross-owner read/write/revocation denial, expiration at
the boundary, and revocation. A deterministic clock makes the expiry test
repeatable without sleeping.

## Use It

- Verify identity on every request; derive the principal from trusted
  authentication middleware, never from a `user_id` field or model output.
- Treat session handles as bearer secrets. Use high entropy, do not place
  them in URLs or logs, and use secure cookies (`Secure`, `HttpOnly`, and
  appropriate `SameSite`) with CSRF protection when cookies authenticate
  browser requests.
- Enforce owner and tenant boundaries on every conversation read, append,
  retrieval, and deletion—not only when creating the session.
- Expire idle sessions, revoke them on logout or suspected compromise, and
  invalidate sessions after account or credential changes where appropriate.
- Keep authentication, session ownership, and authorization to call tools
  as separate checks.

## Exercises

1. Add a tenant to `Principal` and `Session`; reject access when either
   subject or tenant differs.
2. Add an absolute lifetime as well as an idle timeout, and prove that
   activity cannot extend the absolute lifetime.
3. Add a logout event that revokes all sessions for one principal without
   affecting other users.

## What This Does Not Protect

This in-memory demo is single-process and does not implement cookies, CSRF
protection, an identity provider, or durable shared session storage. A
compromised authenticated client can still act as its principal until its
session is revoked or expires. Production deployments need transport
security, provider-backed authentication, durable revocation, and
authorization checks at every data and tool boundary.
