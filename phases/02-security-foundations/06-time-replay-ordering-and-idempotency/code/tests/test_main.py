import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import (
    DEMO_KEY,
    IdempotencyConflict,
    IdempotencyStore,
    ReplayProtector,
    make_event,
    run_scenario,
    sign_event,
)


class ReplayProtectionTests(unittest.TestCase):
    def setUp(self):
        self.guard = ReplayProtector(DEMO_KEY, "ai-gateway", 30, lambda: 1_000.0)

    def test_valid_signed_event_is_accepted(self):
        event = make_event()
        result = self.guard.accept(event, sign_event(DEMO_KEY, event))
        self.assertTrue(result["accepted"])
        self.assertEqual(result["reason"], "accepted")

    def test_tampering_wrong_audience_and_invalid_signature_are_rejected(self):
        event = make_event()
        signature = sign_event(DEMO_KEY, event)
        changed = make_event()
        changed.payload["status"] = "deleted"
        self.assertEqual(self.guard.accept(changed, signature)["reason"], "invalid_signature")

        other_audience = make_event(audience="another-service")
        self.assertEqual(
            self.guard.accept(other_audience, sign_event(DEMO_KEY, other_audience))["reason"],
            "wrong_audience",
        )
        self.assertEqual(self.guard.accept(event, "00" * 32)["reason"], "invalid_signature")
        self.assertEqual(self.guard.accept(event, "é" * 64)["reason"], "invalid_signature")

    def test_stale_and_future_timestamps_are_rejected(self):
        stale = make_event(timestamp=969)
        future = make_event(timestamp=1_031, nonce="future-nonce")
        self.assertEqual(
            self.guard.accept(stale, sign_event(DEMO_KEY, stale))["reason"],
            "timestamp_outside_window",
        )
        self.assertEqual(
            self.guard.accept(future, sign_event(DEMO_KEY, future))["reason"],
            "timestamp_outside_window",
        )

    def test_malformed_timestamp_and_payload_fail_closed(self):
        huge_timestamp = make_event(timestamp=10**1000)
        self.assertEqual(self.guard.accept(huge_timestamp, "unused")["reason"], "invalid_envelope")
        bad_payload = make_event()
        bad_payload.payload["not-json"] = float("nan")
        self.assertEqual(self.guard.accept(bad_payload, "unused")["reason"], "invalid_payload")

    def test_nonce_is_consumed_only_once(self):
        event = make_event()
        signature = sign_event(DEMO_KEY, event)
        self.assertTrue(self.guard.accept(event, signature)["accepted"])
        self.assertEqual(self.guard.accept(event, signature)["reason"], "nonce_replay")

    def test_sequence_gap_does_not_consume_nonce_and_can_recover_in_order(self):
        results = run_scenario("sequence-gap")
        self.assertEqual(
            [result["reason"] for result in results],
            ["sequence_gap_expected_1", "accepted", "accepted"],
        )
        self.assertEqual(results[0]["trace"]["nonce"], "passed")
        self.assertEqual(results[0]["trace"]["ordering"], "blocked")

    def test_old_sequence_is_rejected_even_with_a_new_nonce(self):
        first = make_event(1, nonce="first")
        old = make_event(1, nonce="different")
        self.assertTrue(self.guard.accept(first, sign_event(DEMO_KEY, first))["accepted"])
        self.assertEqual(
            self.guard.accept(old, sign_event(DEMO_KEY, old))["reason"],
            "sequence_replay",
        )

    def test_concurrent_replay_can_be_accepted_only_once(self):
        event = make_event()
        signature = sign_event(DEMO_KEY, event)
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: self.guard.accept(event, signature), range(8)))
        self.assertEqual(sum(result["accepted"] for result in results), 1)


class IdempotencyTests(unittest.TestCase):
    def test_exact_retry_returns_saved_result_without_repeating_effect(self):
        store = IdempotencyStore()
        calls = []

        def operation():
            calls.append("write")
            return {"status": "done"}

        first = store.execute("tenant-a/alice", "key-1", {"action": "update"}, operation)
        retry = store.execute("tenant-a/alice", "key-1", {"action": "update"}, operation)
        self.assertEqual(first, ({"status": "done"}, False))
        self.assertEqual(retry, ({"status": "done"}, True))
        self.assertEqual(calls, ["write"])

    def test_key_is_bound_to_request_and_scope(self):
        store = IdempotencyStore()
        store.execute("tenant-a/alice", "key-1", {"action": "update"}, lambda: "saved")
        with self.assertRaises(IdempotencyConflict):
            store.execute("tenant-a/alice", "key-1", {"action": "delete"}, lambda: "wrong")
        self.assertEqual(
            store.execute("tenant-b/alice", "key-1", {"action": "delete"}, lambda: "other"),
            ("other", False),
        )

    def test_canonical_object_key_order_does_not_change_fingerprint(self):
        store = IdempotencyStore()
        first = store.execute("scope", "key", {"a": 1, "b": 2}, lambda: "saved")
        retry = store.execute("scope", "key", {"b": 2, "a": 1}, lambda: "wrong")
        self.assertEqual(first, ("saved", False))
        self.assertEqual(retry, ("saved", True))

    def test_concurrent_retries_execute_once(self):
        store = IdempotencyStore()
        calls = []

        def operation():
            calls.append("write")
            return "saved"

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(
                lambda _: store.execute("scope", "same-key", {"action": "write"}, operation),
                range(8),
            ))
        self.assertEqual(calls, ["write"])
        self.assertEqual(sum(not replayed for _, replayed in results), 1)

    def test_key_validation_and_unknown_scenario(self):
        store = IdempotencyStore()
        with self.assertRaises(ValueError):
            store.execute("", "key", {}, lambda: None)
        with self.assertRaises(ValueError):
            store.execute("scope", "x" * 129, {}, lambda: None)
        with self.assertRaises(ValueError):
            store.execute("scope", "key", [], lambda: None)
        with self.assertRaises(ValueError):
            run_scenario("arbitrary")

    def test_scenarios_distinguish_replay_from_safe_retry(self):
        self.assertEqual(run_scenario("replay-event")[1]["reason"], "nonce_replay")
        self.assertEqual(run_scenario("idempotent-retry")[1]["outcome"], "replayed")
        self.assertEqual(run_scenario("key-conflict")[1]["outcome"], "denied")
        self.assertEqual(
            sum(row["outcome"] == "executed" for row in run_scenario("concurrent-retry")),
            1,
        )


if __name__ == "__main__":
    unittest.main()
