# Secrets Handling for Model and Tool Credentials

> Treat every credential as a capability: give it only to the workload that needs it, and never to the model.

**Type:** Build  
**Languages:** Python  
**Prerequisites:** [Integrity with hashes and HMAC](../../01-integrity-hashes-and-hmac/docs/en.md)  
**Time:** ~45 minutes

## Learning Objectives

- Identify places a model or tool credential can leak through an AI application.
- Enforce separate credential access for a model gateway and a tool workload.
- Produce useful audit evidence without recording credential values.

## The Problem

A support agent needs one credential to call its model provider and another
to update tickets. If both are placed in a shared `.env` file and every
component can read them, a bug in the ticket tool can expose the model key.
If an exception includes an `Authorization` header and the application adds
that exception to the prompt or trace, the credential may reach a model,
logging system, or anyone who can read the trace.

An API key is a bearer credential: whoever obtains it may act with the
permissions it grants. The model should not receive provider credentials in
its prompt. The application should make authenticated requests on the model's
behalf, and each tool should receive only its own narrowly scoped credential.

## The Concept

| Control | Security property |
| --- | --- |
| Managed secret storage | Keeps credentials out of source, images, and committed config |
| Workload-specific access | A model gateway cannot read the ticketing tool's credential |
| Fail-closed lookup | Missing or blank credentials stop the operation; no demo or production fallback |
| Safe audit metadata | Records who requested which credential and the outcome, never its value |
| Rotation and revocation | Limits how long a copied or compromised credential remains useful |

This lesson injects a mapping of synthetic values so the behavior is easy to
test offline. Environment variables are used only as a local delivery method
for those fake values; in production, prefer a managed secret service and
workload identity. The workload identity must come from trusted runtime
configuration, not a user request or model output.

## Build It

`code/main.py` implements an explicit access policy:

1. `model-gateway` may request `MODEL_API_KEY`.
2. `ticketing-tool` may request `TICKETING_API_KEY`, but not the model key.
3. Unknown workloads, disallowed names, and missing values fail closed with
   fixed errors that never include a credential.
4. `audit_event()` accepts only safe outcome labels and records metadata.
   It has no argument for a credential value.

The policy is demonstration code, not a production secret manager or identity
system. In production, enforce access in the secret provider as well as in
application code.

## Hands-On Lab

**Scenario.** You own the backend for a support agent. Its model gateway and
ticketing tool use different API credentials. Prove that each workload can
read only its own credential, missing credentials stop access, and the audit
output never contains either value. This lab is local and offline; do not use
real credentials.

Run from the repository root:

```bash
cd phases/02-security-foundations/02-secrets-handling-for-model-and-tool-credentials
MODEL_API_KEY='demo-model-only-not-a-real-key' \
TICKETING_API_KEY='demo-tool-only-not-a-real-key' \
python3 code/main.py
```

The output contains credential names and outcomes, never the demo values:

```output
[
  {
    "event": "credential_lookup",
    "workload": "model-gateway",
    "credential": "MODEL_API_KEY",
    "outcome": "available"
  },
  {
    "event": "credential_lookup",
    "workload": "ticketing-tool",
    "credential": "MODEL_API_KEY",
    "outcome": "access_denied"
  },
  {
    "event": "credential_lookup",
    "workload": "ticketing-tool",
    "credential": "TICKETING_API_KEY",
    "outcome": "available"
  }
]
```

Run the tests:

```bash
python3 -m unittest discover -s code/tests
```

Then remove `TICKETING_API_KEY` from the command and rerun the demo. Its lookup
must report `unavailable`, not silently substitute a default. In
`code/main.py`, temporarily grant `MODEL_API_KEY` to `ticketing-tool` and run
the tests again: the scope-isolation test must fail. Restore the policy after
the experiment.

**Deliverable:** the passing test output and a short note explaining why the
tool's credential cannot be placed in the prompt or shared trace.

## Prove It

```bash
cd code && python3 -m unittest discover -s tests
```

The tests cover allowed reads, cross-workload denial, unknown workloads,
missing and blank values, constrained audit outcomes, and the absence of
credential values from demo events. They use synthetic strings and make no
network requests.

## Use It

- Store secrets in a managed secret service; grant access to workload
  identities with the minimum required permissions.
- Keep provider calls in a backend gateway. Never put API keys in prompts,
  model context, client-side code, exception text, or general-purpose traces.
- Prefer short-lived, audience-bound credentials where supported. Rotate and
  revoke credentials after suspected exposure; do not rely on rotation alone
  to compensate for overbroad access.
- Log the workload, credential identifier, and decision. Do not log the
  credential value or raw authorization headers.
- Treat environment variables as a delivery mechanism, not a vault: child
  processes may inherit them, and process diagnostics or crash reports may
  expose them.

## Exercises

1. Add a `reporting-tool` workload with its own credential and prove it cannot
   read either existing credential.
2. Add a rotation exercise using two synthetic versions; show that revoking
   the old version makes the workload fail closed.
3. Add a prompt/trace fixture and assert that neither synthetic credential
   appears in model input, error output, or audit events.

## What This Does Not Protect

The in-memory mapping and policy are a deterministic teaching model; they do
not encrypt secrets or authenticate real workloads. A compromised process
that is authorized to read a credential can still steal it. Production
systems need provider-side access controls, protected delivery, monitoring,
and a tested revocation path.
