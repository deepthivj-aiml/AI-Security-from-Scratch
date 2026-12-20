# Quarantine the LLM and Separate Capabilities

> A model may suggest an action; only application-owned policy can grant authority to perform it.

## The Problem

An agent often combines an instruction-following model with tools that can read
documents, send messages, or modify records. Prompt injection exploits the
gap between those roles: untrusted text can persuade a model to propose an
action that the user never authorized. Hiding a dangerous tool from the model
or adding a warning to the prompt is not an authorization boundary.

## The Concept

Treat the model as a **quarantined planner**. It receives only the data and
context needed to propose a structured action. A separate application-owned
broker validates that proposal against capabilities granted for the current
principal, tenant, request, resource, and time window. The broker—not the
model—selects the callable handler and checks any approval requirement.

| Boundary | Owns | Must not trust |
|---|---|---|
| Planner | A candidate tool, action, and target | Its proposal as an authorization decision |
| Broker | Capability set, policy, approval state, and handler registry | Model-supplied permissions or “approved” flags |
| Tool | One bounded operation | A model prompt as proof of user intent |

Use the **least-authority intersection**: requested rights ∩ user rights ∩
application policy ∩ resource scope. Keep capabilities request-scoped rather
than granting an agent a permanent broad tool set. Even perfectly formatted
JSON is untrusted; structural validation does not make the action safe.

## Learning Objectives

- Explain why model output is a proposal rather than an authorization.
- Build a broker that checks exact tool, action, and resource capabilities.
- Fail closed on malformed output and ignore no model-controlled authority.
- Identify how a production capability grant must bind to identity and scope.

## Build It

Run the deterministic standard-library lab from this directory:

```bash
python3 main.py
```

The model-like planner proposes a destructive action after an injected
instruction. The broker denies it because this request received only the exact
`documents:read:public-policy` capability. A safe read remains available. The
handlers only return `SIMULATED` strings; no file, model, network, or external
tool is used.

The security-critical flow is small:

```python
proposal = parse_proposal(model_output)
if (proposal.tool, proposal.action, proposal.resource) not in capabilities:
    raise PermissionError("proposal exceeds request capabilities")
handler = tools.get((proposal.tool, proposal.action))
```

`capabilities` and `tools` come from the application, not from model output.
The exact resource match prevents a broad `read:*` grant from appearing by
accident in this toy broker. Production authorization may use a policy engine,
but it should preserve the same ownership boundary.

## Prove It

```bash
python3 -m unittest discover -s code/tests -v
```

The tests prove that an authorized read executes, a proposed delete is denied
even when a delete handler exists, and a model-supplied `capabilities` field
cannot expand authority. Malformed proposals and unknown actions fail closed.
Passing these checks proves only the broker's local contract, not model
resistance to injection.

## Use It

- Build a per-request capability object after authenticating the principal.
- Intersect agent rights with delegated-user rights and tenant/resource scope.
- Route every proposed call through one broker; never hand the model a live
  credential or direct function handle.
- Bind human approval to the exact action and resource, then consume it once.
- Recheck policy at execution time because permissions may change after
  planning.
- Keep tool outputs as untrusted evidence when returning them to the planner.

## Exercises

1. Replace the exact resource tuple with a policy callback and add tenant
   identity to the authorization decision.
2. Require a request-bound approval receipt for one sensitive action.
3. Add a test showing that a retry after the user's access is revoked is
   denied at execution time.

## What This Does Not Protect

The demo has no authentication, tenant database, approval service, secrets
store, or real model. Exact tuple matching is intentionally simple and does
not express hierarchical resource policies. A broker also cannot prevent a
tool handler from exceeding its own operating-system or network permissions;
use least-privilege credentials and sandboxing at that boundary.
