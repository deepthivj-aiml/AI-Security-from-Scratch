# Rate Limits, Quotas, and Cost-Abuse Controls

> Bound how quickly AI work can start, how much it can spend, and what happens when estimates are wrong.

**Type:** Build  
**Languages:** Python  
**Prerequisites:** [Authorization Models for AI Workflows](../../04-authorization-models-for-ai-workflows/docs/en.md)  
**Time:** ~75 minutes

## Learning Objectives

- Implement a thread-safe token bucket that enforces burst and sustained request rates, including weighted work.
- Reserve user and tenant budget before provider work, then reconcile the reservation to actual usage.
- Explain how retries, agent fan-out, streaming, and multiple application replicas change the enforcement design.
- Test that rate and quota denials stop work before a model or tool provider is called.

## The Problem

A tenant deploys an AI support assistant with a generous model context window. An authenticated user can repeatedly submit long requests, ask the agent to call several tools, or cause retries through a failing workflow. Authentication and authorization may all be correct: the user is allowed to use the assistant. Yet a small number of valid requests can consume a shared provider budget, starve other tenants, or create an unexpectedly large invoice.

This is an availability and economic-abuse problem, not just a request-validation problem. The protected assets include provider capacity, tenant fairness, budget limits, and the availability of the service for other users. A request-count limit alone is insufficient: one short classification and one long multi-step agent run may have radically different costs.

## The Concept

Use independent controls for different resources:

| Control | Bounds | Typical scope | Example |
| --- | --- | --- | --- |
| Rate limit | Work admitted over time | User, API key, tenant, route, or provider | 10 request units per second; burst of 20 |
| Quota | Cumulative use over a window or billing period | User, tenant, project, or account | 200,000 tokens or $50 per month |
| Concurrency limit | Work in flight at once | User, tenant, or provider | At most 3 simultaneous model calls |
| Agent budget | Steps or delegated work in one run | Individual run and all child agents | 12 tool calls and 4 model turns total |
| Hard cost ceiling | Maximum exposure for one operation | Request, run, and account | Stop before the next provider call if estimated cost exceeds the remaining budget |

These are not interchangeable. A monthly quota does not stop a one-second burst. A rate limit does not stop a slow, expensive request. A per-user limit does not protect a tenant if many users each consume their full allocation. An agent's per-loop iteration cap does not prevent each iteration from fanning out into unbounded parallel work.

### Token bucket: burst plus sustained rate

A token bucket has a capacity `B`, a refill rate `r` tokens per second, and a current balance `T`. It starts full. At time `t`, replenish by elapsed time and cap at capacity:

```text
T = min(B, T + max(0, t - last_time) * r)
```

An operation with cost `c` is admitted only if `T >= c`; admission subtracts `c`. Capacity allows a short burst, while the refill rate limits sustained throughput. A weighted operation can cost more than one token. For example, a long-context generation or a multi-tool plan can consume three request units, while a lightweight classification consumes one.

The lab uses a lock around a bucket's update so simultaneous threads cannot spend the same token. It uses a monotonic clock in normal operation and an injected clock in deterministic tests. A backwards clock reading must not mint capacity. A bucket per `(tenant, user)` demonstrates one scope; production systems usually layer limits at several scopes, such as user *and* tenant *and* provider.

### Reservation before work; settlement after work

An estimate is not a bill. Before calling the model provider, reserve a conservative estimate against both the user's and tenant's remaining budgets. Reservations count against admission immediately, so concurrent requests cannot each see the same unused balance and overspend it. If admission fails, do not call the provider.

Once work completes, replace the reservation with measured usage:

```text
available = budget - settled_usage - outstanding_reservations
```

If actual usage is lower, release the unused portion. If it is higher, record the actual amount anyway and mark the budget as overrun. Do not silently clamp the charge to the estimate: the provider incurred the cost, and erasing it makes the next admission decision less safe. Once over budget, reject new work until policy or a new billing window permits it.

The sample ledger uses one in-process lock so checking a budget and reserving it are atomic. That is suitable for a deterministic lesson, not for a multi-process service. In production the admission and reservation update need shared atomicity (for example, a database transaction or a correctly designed Redis script). A local counter on each replica multiplies the effective limit by the replica count.

### Estimate and measure the right thing

For model calls, estimate input tokens plus a bounded maximum output, then settle from provider-reported usage when available. Convert token usage to cost with a versioned price table if the budget is monetary. Account for model choice, cached tokens, image/audio units, tool charges, retries, and currency. Keep the token or internal-unit budget separate from money if provider pricing can change.

If a provider cannot report usage, use a conservative bound and mark the measurement as estimated. If the call times out after the provider may have started work, do not assume it was free. Reconcile from provider usage records or charge a conservative amount. On a confirmed failure with no billable work, settle zero to release the reservation. Every reservation needs a deadline and recovery path so a crashed worker cannot hold budget forever; expiry should reconcile uncertainty conservatively rather than blindly returning capacity.

### Put the gate at the right boundary

Authenticate first, derive the principal and tenant from trusted server-side identity, and authorize the requested action. Then enforce request-rate and concurrency controls, reserve the estimated cost, and only then call the provider. Keep a second budget inside the agent run for total turns, tool calls, fan-out, and elapsed time. The gateway budget and run budget cover different failure modes.

Use stable idempotency keys for retried operations so a client or worker retry does not execute the same expensive side effect twice. Rate limiting can reduce retry storms but does not make retries safe. Apply backpressure and bounded exponential backoff; do not retry an overloaded provider immediately in a tight loop.

For streaming calls, reserve enough for the output ceiling before starting. As chunks arrive, reconcile usage incrementally when reliable measurements exist; cancel generation when the hard ceiling is reached. Always settle or conservatively reconcile on completion, cancellation, timeout, and worker crash. A per-request output cap and a total agent-run cap prevent the model from expanding work indefinitely.

## Build It

`code/main.py` implements:

- `TokenBucket`: elapsed-time refill, burst capacity, weighted request cost, and atomic consumption.
- `UsageLedger`: per-user and per-tenant reservations, atomic budget checks, settlement, and overrun recording.
- `run_scenario(name)`: fixed synthetic traffic traces that use the same classes as the unit tests and playground.

The scenarios demonstrate normal settlement, burst rejection, a user quota denial, a tenant-wide quota denial, cost overrun, refill after idle time, and weighted model work. No provider, API key, network call, or real account is involved. The prices and budget values are deliberately abstract integer units, not dollars or real token rates.

## Hands-On Lab

**Scenario.** A synthetic AI gateway accepts requests for `alice` and `bob` in `tenant-a`. It allows a small burst, limits settled plus reserved usage for each user, and separately limits the entire tenant. Before simulated provider work, it reserves the estimate. After simulated work, it records actual usage.

**In the browser:** Open the **Rate limits and cost controls playground** and run each fixed scenario. Predict both the first blocking stage and whether a provider call should have occurred:

| Scenario | Expected observation |
| --- | --- |
| Normal usage | Reservation is made, provider work completes, and actual usage replaces the estimate |
| Burst abuse | The third immediate request is rate-limited; quota and provider stages are skipped |
| User quota | The second request is rejected before provider work because the user's remaining budget is too small |
| Tenant quota | Bob is blocked because Alice's settled usage plus Bob's reservation would exceed the shared tenant budget |
| Cost overrun | The first call is charged actual usage above the estimate; later work is denied |
| Refill | A delay restores a token, admitting the next request |
| Weighted cost | One expensive operation consumes the whole bucket; a following request is blocked |

The animated flow renders the Python scenario's actual stage trace: identity, request rate, budget reservation, provider work, and settlement. It does not call an LLM or execute a tool.

**In the terminal:** From the repository root, run the deterministic burst demonstration:

```bash
python3 phases/02-security-foundations/05-rate-limits-quotas-and-cost-abuse-controls/code/main.py
```

The first two requests settle; the third is blocked before quota reservation or provider work:

```output
[
  {
    "attempt": 1,
    "outcome": "allowed",
    "reason": "settled",
    "trace": {
      "identity": "passed",
      "rate": "passed",
      "quota": "passed",
      "provider": "passed",
      "settlement": "passed"
    },
    "user_spent": 1,
    "tenant_spent": 1
  },
  {
    "attempt": 2,
    "outcome": "allowed",
    "reason": "settled",
    "trace": {
      "identity": "passed",
      "rate": "passed",
      "quota": "passed",
      "provider": "passed",
      "settlement": "passed"
    },
    "user_spent": 2,
    "tenant_spent": 2
  },
  {
    "attempt": 3,
    "outcome": "denied",
    "reason": "rate_limited",
    "trace": {
      "identity": "passed",
      "rate": "blocked",
      "quota": "skipped",
      "provider": "skipped",
      "settlement": "skipped"
    },
    "user_spent": 2,
    "tenant_spent": 2
  }
]
```

Run the focused tests:

```bash
python3 -m unittest discover -s phases/02-security-foundations/05-rate-limits-quotas-and-cost-abuse-controls/code/tests
```

Then inspect `run_scenario("overrun")` and explain why the recorded user spend becomes 13 even though the reserved estimate was 8. The answer is that actual incurred usage must remain visible and affect subsequent admission.

**Deliverable:** a short policy table naming the rate bucket scope, burst capacity, refill rate, user budget, tenant budget, cost-estimation method, and overrun response for one hypothetical AI endpoint. Label unknown production values as assumptions; do not copy the synthetic values as a recommended limit.

## Prove It

```bash
cd phases/02-security-foundations/05-rate-limits-quotas-and-cost-abuse-controls/code
python3 -m unittest discover -s tests
```

Tests establish that initial burst capacity is finite, refill follows elapsed time, weighted work consumes multiple units, clock rollback cannot mint tokens, concurrent reservations cannot overspend a budget, user and tenant limits are independent, actual overruns are recorded, duplicate settlement is rejected, and blocked rate/quota checks do not reach provider work.

## Use It

- Derive user, tenant, and project scopes from verified identity and server-side records; never trust a model-proposed tenant or budget.
- Enforce layered limits: burst and sustained rate, concurrent calls, per-run steps/fan-out, per-user budget, tenant budget, and a provider-wide ceiling.
- Reserve before every billable provider/tool action. Include outstanding reservations in admission and settle on success, failure, timeout, cancellation, and recovery.
- Estimate conservatively. Bound input, output, tool, and retry costs; record model and price-table versions with the usage event.
- Use shared atomic state when running multiple replicas. Define reservation expiry, idempotency, crash recovery, and reconciliation with provider billing records.
- Return a retryable rate-limit response such as HTTP 429 with a bounded `Retry-After` when appropriate. For exhausted hard quotas, distinguish reset timing from temporary throttling.
- Apply fair scheduling so one tenant's backlog cannot monopolize provider concurrency. Use queues and backpressure instead of accepting unlimited work.
- Monitor denials, queue age, active reservations, estimate-to-actual error, usage by model/tenant, and provider cost. Alert on anomalies without logging prompts, credentials, or unnecessary user content.
- Treat limits as security policy: test boundary values, simultaneous requests, retries, high fan-out, provider timeouts, streaming cancellation, and multi-replica behavior.

## Exercises

1. Add a concurrency semaphore per tenant and prove one tenant cannot hold all provider slots.
2. Replace abstract usage units with a versioned model price table and test input/output token pricing plus a changed model price.
3. Add a simulated timeout after provider admission. Reconcile it conservatively and prove a retry with the same idempotency key cannot create a second charge or side effect.
4. Add a per-run agent budget shared across child-agent requests; show that spawning more workers cannot reset the parent budget.
5. Add a reservation expiry/recovery test. Explain how your chosen recovery policy handles a provider call whose final usage is unknown.

## What This Does Not Protect

The in-process lock protects only threads sharing this Python object. It does not coordinate processes, containers, regions, or provider-side spending, and the integer units are not a model-price calculator. Real systems need shared atomic storage, provider-specific usage reconciliation, durable reservations, cancellation, fairness, and operational limits. Limits also do not distinguish abusive users from legitimate high demand by themselves; tune them using measured workloads, clear error behavior, and an appeal or quota-increase path.
