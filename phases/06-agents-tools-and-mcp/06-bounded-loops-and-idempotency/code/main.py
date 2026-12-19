"""Bound agent execution and make duplicated tool requests idempotent."""
from dataclasses import dataclass
import hashlib
import json
from typing import Callable


@dataclass
class Budget:
    max_steps: int
    max_cost: int
    max_retries: int
    steps: int = 0
    cost: int = 0
    retries: int = 0

    def charge(self, cost=1, retry=False):
        self.steps += 1
        self.cost += cost
        if retry:
            self.retries += 1
        if self.steps > self.max_steps:
            raise RuntimeError("step budget exhausted")
        if self.cost > self.max_cost:
            raise RuntimeError("cost budget exhausted")
        if self.retries > self.max_retries:
            raise RuntimeError("retry budget exhausted")


class IdempotencyStore:
    def __init__(self):
        self.results = {}

    @staticmethod
    def key(user, tool, action, resource, body):
        payload = json.dumps(
            [user, tool, action, resource, body], sort_keys=False, separators=(",", ":")
        ).encode()
        return hashlib.sha256(payload).hexdigest()

    def execute_once(self, key, operation: Callable):
        if key in self.results:
            return self.results[key], True
        result = operation()
        self.results[key] = result
        return result, False


def run_idempotent(budget, store, request, operation):
    key = IdempotencyStore.key(*request)
    budget.charge(request[-1].get("cost", 1), request[-1].get("retry", False))
    return store.execute_once(key, operation)


if __name__ == "__main__":
    budget, store, calls = Budget(5, 5, 1), IdempotencyStore(), []
    request = ("alice", "refunds", "create", "order-42", {"amount": 50, "cost": 2})
    operation = lambda: calls.append(request) or "refund-created"
    print(run_idempotent(budget, store, request, operation))
    print(run_idempotent(budget, store, request, operation))
    print("underlying calls:", len(calls))
