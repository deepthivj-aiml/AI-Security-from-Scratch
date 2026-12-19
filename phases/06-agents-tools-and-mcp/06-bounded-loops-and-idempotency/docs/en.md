# Bounded Loops and Idempotency

## The Problem

Agents retry, branch, and call tools more than once. Without explicit step,
cost, and retry budgets, a small model mistake can become a loop. Without
idempotency, retrying the same side effect can create two refunds or two
tickets.

## The Concept

Treat the loop as a state machine with finite budgets. Bind an operation key to
the authenticated user, tool, action, resource, and body. Store the result
under that key and return it for an exact duplicate before running the tool.
Budgets are checked on every attempt, including a duplicate.

## Build It

`code/main.py` has a `Budget` that fails when step, cost, or retry limits are
exceeded. `IdempotencyStore` hashes a full operation and returns a stored
result for the exact duplicate.

```bash
python3 code/main.py
```

## Prove It

```bash
cd code && python3 -m unittest discover -s tests
```

The tests prove that duplicate side effects execute once, a key binds every
operation field, budget exhaustion stops a loop, and a duplicate cannot bypass
the budget check.

## Use It

Production idempotency stores require an atomic insert-or-get and a retention
policy. Budgets should exist per run, user, tenant, and daily cost window.
Return a typed termination reason so operators can distinguish expected
completion from forced stopping.

## Exercises

1. Use SQLite to implement atomic insert-or-get across processes.
2. Add a branching budget and a maximum wall-clock duration.
3. Define when an idempotency key may be reused after an operation changes.

## What This Does Not Protect

The memory store is single-process and loses data on restart. Hash collisions
are negligible but the call's canonical semantics still need a version. A
stable key does not make two semantically different requests equivalent.
