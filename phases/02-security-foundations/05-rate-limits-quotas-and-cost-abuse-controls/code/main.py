"""Simulate per-user request limits and reserved, reconciled usage budgets."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
import json
import time


class SimulatedClock:
    def __init__(self):
        self.value = 0.0

    def __call__(self) -> float:
        return self.value

    def advance(self, seconds: float) -> None:
        if seconds < 0:
            raise ValueError("clock cannot move backwards")
        self.value += seconds


class TokenBucket:
    def __init__(self, capacity: int, refill_per_second: float, clock=time.monotonic):
        if capacity <= 0 or refill_per_second < 0:
            raise ValueError("capacity must be positive and refill rate non-negative")
        self.capacity = capacity
        self.refill_per_second = refill_per_second
        self.clock = clock
        self.tokens = float(capacity)
        self.updated_at = clock()
        self.lock = Lock()

    def consume(self, units: int = 1) -> bool:
        if units <= 0 or units > self.capacity:
            raise ValueError("request cost must fit the bucket capacity")
        with self.lock:
            now = max(self.clock(), self.updated_at)
            self.tokens = min(
                self.capacity,
                self.tokens + (now - self.updated_at) * self.refill_per_second,
            )
            self.updated_at = now
            if self.tokens < units:
                return False
            self.tokens -= units
            return True


class UsageLedger:
    def __init__(self, user_budget: int, tenant_budget: int):
        if user_budget < 0 or tenant_budget < 0:
            raise ValueError("budgets cannot be negative")
        self.user_budget = user_budget
        self.tenant_budget = tenant_budget
        self.spent_by_user = defaultdict(int)
        self.spent_by_tenant = defaultdict(int)
        self.reserved_by_user = defaultdict(int)
        self.reserved_by_tenant = defaultdict(int)
        self.pending = {}
        self.next_id = 1
        self.lock = Lock()

    def reserve(self, user: str, tenant: str, units: int) -> int | None:
        if not user or not tenant or units <= 0:
            raise ValueError("user, tenant, and positive estimated units are required")
        key = (tenant, user)
        with self.lock:
            if self.spent_by_user[key] + self.reserved_by_user[key] + units > self.user_budget:
                return None
            if self.spent_by_tenant[tenant] + self.reserved_by_tenant[tenant] + units > self.tenant_budget:
                return None
            reservation_id = self.next_id
            self.next_id += 1
            self.pending[reservation_id] = (key, tenant, units)
            self.reserved_by_user[key] += units
            self.reserved_by_tenant[tenant] += units
            return reservation_id

    def settle(self, reservation_id: int, actual_units: int) -> bool:
        if actual_units < 0:
            raise ValueError("actual usage cannot be negative")
        with self.lock:
            reservation = self.pending.pop(reservation_id, None)
            if reservation is None:
                raise KeyError("unknown or already settled reservation")
            key, tenant, reserved_units = reservation
            self.reserved_by_user[key] -= reserved_units
            self.reserved_by_tenant[tenant] -= reserved_units
            self.spent_by_user[key] += actual_units
            self.spent_by_tenant[tenant] += actual_units
            return (
                self.spent_by_user[key] > self.user_budget
                or self.spent_by_tenant[tenant] > self.tenant_budget
            )

    def usage(self, user: str, tenant: str) -> dict[str, int]:
        with self.lock:
            key = (tenant, user)
            return {
                "user_spent": self.spent_by_user[key],
                "user_reserved": self.reserved_by_user[key],
                "tenant_spent": self.spent_by_tenant[tenant],
                "tenant_reserved": self.reserved_by_tenant[tenant],
            }


SCENARIOS = {
    "normal": {
        "label": "Normal usage · reservation settles below estimate",
        "description": "Reserve an upper bound before a model call; settle the measured usage afterward.",
        "capacity": 3, "refill": 1, "user_budget": 10, "tenant_budget": 24,
        "requests": [
            {"user": "alice", "tenant": "tenant-a", "estimate": 5, "actual": 3},
            {"user": "alice", "tenant": "tenant-a", "estimate": 4, "actual": 4},
        ],
    },
    "burst": {
        "label": "Burst abuse · token bucket blocks the third call",
        "description": "A per-user bucket absorbs a small burst, then rejects excess requests.",
        "capacity": 2, "refill": 0.5, "user_budget": 20, "tenant_budget": 40,
        "requests": [
            {"user": "alice", "tenant": "tenant-a", "estimate": 1, "actual": 1},
            {"user": "alice", "tenant": "tenant-a", "estimate": 1, "actual": 1},
            {"user": "alice", "tenant": "tenant-a", "estimate": 1, "actual": 1},
        ],
    },
    "user-quota": {
        "label": "User quota · reject before provider call",
        "description": "A request can fit the tenant budget but exceed its user's remaining quota.",
        "capacity": 10, "refill": 1, "user_budget": 5, "tenant_budget": 24,
        "requests": [
            {"user": "alice", "tenant": "tenant-a", "estimate": 4, "actual": 3},
            {"user": "alice", "tenant": "tenant-a", "estimate": 3, "actual": 2},
        ],
    },
    "tenant-quota": {
        "label": "Tenant quota · aggregate users before admission",
        "description": "Independent users share one tenant budget, so reservations aggregate.",
        "capacity": 10, "refill": 1, "user_budget": 8, "tenant_budget": 5,
        "requests": [
            {"user": "alice", "tenant": "tenant-a", "estimate": 3, "actual": 3},
            {"user": "bob", "tenant": "tenant-a", "estimate": 3, "actual": 3},
        ],
    },
    "overrun": {
        "label": "Cost overrun · charge actual provider usage",
        "description": "Usage exceeded the estimate; record the incurred cost and deny later work.",
        "capacity": 5, "refill": 0, "user_budget": 10, "tenant_budget": 20,
        "requests": [
            {"user": "alice", "tenant": "tenant-a", "estimate": 8, "actual": 13},
            {"user": "alice", "tenant": "tenant-a", "estimate": 1, "actual": 1},
        ],
    },
    "refill": {
        "label": "Refill · admit again after a delay",
        "description": "An idle user regains token-bucket capacity at the configured refill rate.",
        "capacity": 1, "refill": 1, "user_budget": 8, "tenant_budget": 16,
        "requests": [
            {"user": "alice", "tenant": "tenant-a", "estimate": 1, "actual": 1, "after": 1},
            {"user": "alice", "tenant": "tenant-a", "estimate": 1, "actual": 1},
        ],
    },
    "weighted": {
        "label": "Weighted cost · expensive operation consumes more capacity",
        "description": "A long-context request costs multiple rate units rather than counting as one call.",
        "capacity": 3, "refill": 0.5, "user_budget": 20, "tenant_budget": 40,
        "requests": [
            {"user": "alice", "tenant": "tenant-a", "rate_units": 3, "estimate": 4, "actual": 3},
            {"user": "alice", "tenant": "tenant-a", "estimate": 1, "actual": 1},
        ],
    },
}

STAGES = ("identity", "rate", "quota", "provider", "settlement")


def run_scenario(name: str) -> list[dict]:
    if name not in SCENARIOS:
        raise ValueError("unknown scenario")
    config = SCENARIOS[name]
    clock = SimulatedClock()
    ledger = UsageLedger(config["user_budget"], config["tenant_budget"])
    buckets = {}
    results = []

    for number, request in enumerate(config["requests"], 1):
        user, tenant = request["user"], request["tenant"]
        trace = {stage: "skipped" for stage in STAGES}
        trace["identity"] = "passed" if user and tenant else "blocked"
        outcome, reason, actual = "denied", "invalid_identity", None

        if trace["identity"] == "passed":
            key = (tenant, user)
            bucket = buckets.setdefault(
                key, TokenBucket(config["capacity"], config["refill"], clock)
            )
            if bucket.consume(request.get("rate_units", 1)):
                trace["rate"] = "passed"
                reservation_id = ledger.reserve(user, tenant, request["estimate"])
                if reservation_id is None:
                    trace["quota"] = "blocked"
                    reason = "quota_exceeded"
                else:
                    trace["quota"] = trace["provider"] = "passed"
                    actual = request["actual"]
                    overrun = ledger.settle(reservation_id, actual)
                    trace["settlement"] = "overrun" if overrun else "passed"
                    outcome = "overrun" if overrun else "allowed"
                    reason = "actual_usage_exceeded_budget" if overrun else "settled"
            else:
                trace["rate"] = "blocked"
                reason = "rate_limited"

        usage = ledger.usage(user, tenant)
        results.append({
            "attempt": number,
            "user": user,
            "tenant": tenant,
            "rate_units": request.get("rate_units", 1),
            "estimated_units": request["estimate"],
            "actual_units": actual,
            "outcome": outcome,
            "reason": reason,
            "trace": trace,
            **usage,
        })
        clock.advance(request.get("after", 0))
    return results


def demo() -> list[dict]:
    fields = ("attempt", "outcome", "reason", "trace", "user_spent", "tenant_spent")
    return [{field: result[field] for field in fields} for result in run_scenario("burst")]


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2))
