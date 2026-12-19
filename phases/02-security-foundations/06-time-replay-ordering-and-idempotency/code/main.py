"""Verify signed event freshness and make synthetic operations idempotent."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import hashlib
import hmac
import json
import math
from threading import Lock


def _is_finite_number(value) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


@dataclass(frozen=True)
class EventEnvelope:
    issuer: str
    audience: str
    stream: str
    sequence: int
    event_id: str
    timestamp: float
    nonce: str
    payload: dict


def canonical_json(value: dict) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def event_bytes(event: EventEnvelope) -> bytes:
    return canonical_json({
        "version": 1,
        "issuer": event.issuer,
        "audience": event.audience,
        "stream": event.stream,
        "sequence": event.sequence,
        "event_id": event.event_id,
        "timestamp": event.timestamp,
        "nonce": event.nonce,
        "payload": event.payload,
    })


def sign_event(key: bytes, event: EventEnvelope) -> str:
    return hmac.new(key, event_bytes(event), hashlib.sha256).hexdigest()


class ReplayProtector:
    checks = ("structure", "signature", "audience", "freshness", "nonce", "ordering")

    def __init__(self, key: bytes, audience: str, max_skew_seconds: float, clock):
        if (
            not isinstance(key, bytes)
            or not key
            or not isinstance(audience, str)
            or not audience
            or not _is_finite_number(max_skew_seconds)
            or max_skew_seconds < 0
            or not callable(clock)
        ):
            raise ValueError("a byte key, audience, callable clock, and finite non-negative skew are required")
        self.key = key
        self.audience = audience
        self.max_skew_seconds = max_skew_seconds
        self.clock = clock
        self.seen_nonces = {}
        self.last_sequence = {}
        self.lock = Lock()

    def _result(self, accepted: bool, reason: str, trace: dict[str, str]) -> dict:
        return {"accepted": accepted, "reason": reason, "trace": trace.copy()}

    def accept(self, event: EventEnvelope, signature: str) -> dict:
        trace = {check: "skipped" for check in self.checks}
        if (
            not isinstance(event, EventEnvelope)
            or any(not isinstance(value, str) or not value for value in (
                event.issuer, event.audience, event.stream, event.event_id, event.nonce
            ))
            or not isinstance(event.payload, dict)
            or isinstance(event.sequence, bool)
            or not isinstance(event.sequence, int)
            or event.sequence < 1
            or not _is_finite_number(event.timestamp)
        ):
            trace["structure"] = "blocked"
            return self._result(False, "invalid_envelope", trace)
        try:
            body = event_bytes(event)
        except (TypeError, ValueError):
            trace["structure"] = "blocked"
            return self._result(False, "invalid_payload", trace)
        trace["structure"] = "passed"

        if (
            not isinstance(signature, str)
            or len(signature) != 64
            or not signature.isascii()
            or any(character not in "0123456789abcdef" for character in signature)
            or not hmac.compare_digest(
                hmac.new(self.key, body, hashlib.sha256).hexdigest(), signature
            )
        ):
            trace["signature"] = "blocked"
            return self._result(False, "invalid_signature", trace)
        trace["signature"] = "passed"

        if event.audience != self.audience:
            trace["audience"] = "blocked"
            return self._result(False, "wrong_audience", trace)
        trace["audience"] = "passed"

        now = self.clock()
        if not _is_finite_number(now):
            raise RuntimeError("clock returned a non-finite value")
        if abs(now - event.timestamp) > self.max_skew_seconds:
            trace["freshness"] = "blocked"
            return self._result(False, "timestamp_outside_window", trace)
        trace["freshness"] = "passed"

        nonce_key = (event.issuer, event.nonce)
        stream_key = (event.issuer, event.stream)
        with self.lock:
            # ponytail: O(n) expiry scan; use a TTL index in a high-volume shared store.
            expired = [key for key, expiry in self.seen_nonces.items() if expiry < now]
            for key in expired:
                del self.seen_nonces[key]
            if nonce_key in self.seen_nonces:
                trace["nonce"] = "blocked"
                return self._result(False, "nonce_replay", trace)
            trace["nonce"] = "passed"

            expected = self.last_sequence.get(stream_key, 0) + 1
            if event.sequence < expected:
                trace["ordering"] = "blocked"
                return self._result(False, "sequence_replay", trace)
            if event.sequence > expected:
                trace["ordering"] = "blocked"
                return self._result(False, f"sequence_gap_expected_{expected}", trace)

            self.seen_nonces[nonce_key] = event.timestamp + self.max_skew_seconds
            self.last_sequence[stream_key] = event.sequence
            trace["ordering"] = "passed"
        return self._result(True, "accepted", trace)


class IdempotencyConflict(ValueError):
    pass


class IdempotencyStore:
    def __init__(self):
        self.records = {}
        self.lock = Lock()

    def execute(self, scope: str, key: str, request: dict, operation):
        if not isinstance(scope, str) or not scope or not isinstance(key, str) or not key or len(key) > 128:
            raise ValueError("a non-empty scope and idempotency key of at most 128 characters are required")
        if not isinstance(request, dict):
            raise ValueError("request must be an object")
        fingerprint = hashlib.sha256(canonical_json(request)).digest()
        record_key = (scope, key)
        # ponytail: global lock serializes keys; use a durable unique key or per-key coordination for throughput.
        with self.lock:
            existing = self.records.get(record_key)
            if existing is not None:
                previous_fingerprint, response = existing
                if not hmac.compare_digest(previous_fingerprint, fingerprint):
                    raise IdempotencyConflict("key was already used for a different request")
                return response, True
            response = operation()
            self.records[record_key] = (fingerprint, response)
            return response, False


SCENARIOS = {
    "fresh-event": {
        "label": "Fresh signed event · accept sequence 1",
        "description": "A valid, recent event for this audience is accepted once.",
    },
    "replay-event": {
        "label": "Exact replay · reject the reused nonce",
        "description": "The second delivery repeats the same authenticated nonce and sequence.",
    },
    "stale-event": {
        "label": "Stale timestamp · reject outside the freshness window",
        "description": "A valid signature does not make an old event fresh.",
    },
    "future-event": {
        "label": "Future timestamp · reject clock-skew abuse",
        "description": "An event too far ahead of the receiver's clock is not admitted.",
    },
    "sequence-gap": {
        "label": "Out of order · hold the gap, then accept in order",
        "description": "Sequence 2 is retried after sequence 1; the rejected gap did not consume its nonce.",
    },
    "idempotent-retry": {
        "label": "Safe retry · return the original result",
        "description": "An exact API retry returns the saved response without repeating the side effect.",
    },
    "key-conflict": {
        "label": "Key conflict · reject changed request",
        "description": "A key bound to one request cannot be reused for a different body or action.",
    },
    "concurrent-retry": {
        "label": "Concurrent retries · execute the side effect once",
        "description": "Competing workers race on one scoped key; atomic insert-or-get admits one execution.",
    },
}

DEMO_KEY = b"synthetic-only-lesson-key"
NOW = 1_000.0
REQUEST = {
    "tenant": "tenant-a",
    "principal": "alice",
    "action": "ticket:update",
    "resource": "ticket-17",
    "body": {"status": "resolved"},
}


def make_event(sequence=1, *, timestamp=NOW, nonce=None, audience="ai-gateway"):
    return EventEnvelope(
        issuer="support-service",
        audience=audience,
        stream="tenant-a/ticket-17",
        sequence=sequence,
        event_id=f"event-{sequence}",
        timestamp=timestamp,
        nonce=nonce or f"nonce-{sequence}",
        payload={"status": "resolved", "ticket": "ticket-17"},
    )


def _event_result(attempt: int, event: EventEnvelope, result: dict) -> dict:
    return {
        "attempt": attempt,
        "event_id": event.event_id,
        "sequence": event.sequence,
        "outcome": "accepted" if result["accepted"] else "denied",
        "reason": result["reason"],
        "trace": result["trace"],
    }


def _idempotency_result(attempt: int, store: IdempotencyStore, request: dict) -> dict:
    trace = {
        "structure": "not_applicable",
        "signature": "not_applicable",
        "audience": "not_applicable",
        "freshness": "not_applicable",
        "nonce": "not_applicable",
        "ordering": "not_applicable",
        "idempotency": "passed",
        "effect": "skipped",
    }
    calls = []

    def operation():
        calls.append("committed")
        return {"status": "updated", "version": 8}

    try:
        response, replayed = store.execute("tenant-a/alice", "request-42", request, operation)
    except IdempotencyConflict:
        trace["idempotency"] = "blocked"
        return {
            "attempt": attempt,
            "outcome": "denied",
            "reason": "idempotency_key_conflict",
            "effect_executed": False,
            "trace": trace,
        }
    trace["idempotency"] = "replayed" if replayed else "passed"
    trace["effect"] = "skipped" if replayed else "executed"
    return {
        "attempt": attempt,
        "outcome": "replayed" if replayed else "executed",
        "reason": "prior_result_returned" if replayed else "side_effect_committed",
        "response": response,
        "effect_executed": bool(calls),
        "trace": trace,
    }


def run_scenario(name: str) -> list[dict]:
    if name not in SCENARIOS:
        raise ValueError("unknown scenario")

    if name in {"fresh-event", "replay-event", "stale-event", "future-event", "sequence-gap"}:
        guard = ReplayProtector(DEMO_KEY, "ai-gateway", 30, lambda: NOW)
        if name == "fresh-event":
            events = [make_event()]
        elif name == "replay-event":
            event = make_event()
            events = [event, event]
        elif name == "stale-event":
            events = [make_event(timestamp=NOW - 31)]
        elif name == "future-event":
            events = [make_event(timestamp=NOW + 31)]
        else:
            event_one = make_event(1, nonce="nonce-one")
            event_two = make_event(2, nonce="nonce-two")
            events = [event_two, event_one, event_two]
        return [
            _event_result(index, event, guard.accept(event, sign_event(DEMO_KEY, event)))
            for index, event in enumerate(events, 1)
        ]

    store = IdempotencyStore()
    if name == "idempotent-retry":
        return [
            _idempotency_result(1, store, REQUEST),
            _idempotency_result(2, store, REQUEST),
        ]
    if name == "key-conflict":
        changed = {**REQUEST, "body": {"status": "closed"}}
        return [
            _idempotency_result(1, store, REQUEST),
            _idempotency_result(2, store, changed),
        ]

    calls = []

    def operation():
        calls.append("committed")
        return {"status": "updated", "version": 8}

    def attempt(index):
        response, replayed = store.execute("tenant-a/alice", "request-42", REQUEST, operation)
        return {
            "attempt": index + 1,
            "outcome": "replayed" if replayed else "executed",
            "reason": "prior_result_returned" if replayed else "side_effect_committed",
            "effect_executed": not replayed,
            "trace": {
                "structure": "not_applicable",
                "signature": "not_applicable",
                "audience": "not_applicable",
                "freshness": "not_applicable",
                "nonce": "not_applicable",
                "ordering": "not_applicable",
                "idempotency": "replayed" if replayed else "passed",
                "effect": "skipped" if replayed else "executed",
            },
            "response": response,
        }

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(attempt, range(4)))
    return results


def demo() -> list[dict]:
    return [
        {key: result[key] for key in ("attempt", "outcome", "reason", "trace")}
        for result in run_scenario("replay-event")
    ]


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2))
