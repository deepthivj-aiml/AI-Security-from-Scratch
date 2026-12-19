import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import SimulatedClock, TokenBucket, UsageLedger, run_scenario


class TokenBucketTests(unittest.TestCase):
    def test_capacity_allows_initial_burst_then_blocks(self):
        clock = SimulatedClock()
        bucket = TokenBucket(2, 0.5, clock)
        self.assertTrue(bucket.consume())
        self.assertTrue(bucket.consume())
        self.assertFalse(bucket.consume())

    def test_refill_is_proportional_to_elapsed_time(self):
        clock = SimulatedClock()
        bucket = TokenBucket(2, 0.5, clock)
        self.assertTrue(bucket.consume(2))
        clock.advance(1)
        self.assertFalse(bucket.consume())
        clock.advance(1)
        self.assertTrue(bucket.consume())

    def test_weighted_requests_must_fit_available_tokens(self):
        clock = SimulatedClock()
        bucket = TokenBucket(3, 0, clock)
        self.assertTrue(bucket.consume(3))
        self.assertFalse(bucket.consume())
        with self.assertRaises(ValueError):
            bucket.consume(4)

    def test_clock_rollback_does_not_create_tokens(self):
        clock = SimulatedClock()
        bucket = TokenBucket(2, 1, clock)
        self.assertTrue(bucket.consume(2))
        clock.advance(1)
        self.assertFalse(bucket.consume(2))
        clock.value = 0
        self.assertFalse(bucket.consume(2))


class UsageLedgerTests(unittest.TestCase):
    def test_reservation_reconciles_down_to_actual_usage(self):
        ledger = UsageLedger(10, 20)
        reservation = ledger.reserve("alice", "tenant-a", 8)
        self.assertIsNotNone(reservation)
        self.assertFalse(ledger.settle(reservation, 3))
        self.assertEqual(
            ledger.usage("alice", "tenant-a"),
            {"user_spent": 3, "user_reserved": 0, "tenant_spent": 3, "tenant_reserved": 0},
        )
        self.assertIsNotNone(ledger.reserve("alice", "tenant-a", 7))

    def test_reservations_enforce_user_and_shared_tenant_budgets(self):
        ledger = UsageLedger(5, 6)
        first = ledger.reserve("alice", "tenant-a", 4)
        self.assertIsNotNone(first)
        self.assertIsNone(ledger.reserve("alice", "tenant-a", 2))
        second = ledger.reserve("bob", "tenant-a", 2)
        self.assertIsNotNone(second)
        self.assertIsNone(ledger.reserve("carol", "tenant-a", 1))

    def test_actual_overrun_is_charged_and_reported(self):
        ledger = UsageLedger(10, 20)
        reservation = ledger.reserve("alice", "tenant-a", 8)
        self.assertTrue(ledger.settle(reservation, 13))
        self.assertEqual(ledger.usage("alice", "tenant-a")["user_spent"], 13)
        self.assertIsNone(ledger.reserve("alice", "tenant-a", 1))

    def test_settlement_is_single_use(self):
        ledger = UsageLedger(10, 20)
        reservation = ledger.reserve("alice", "tenant-a", 2)
        ledger.settle(reservation, 1)
        with self.assertRaises(KeyError):
            ledger.settle(reservation, 1)

    def test_concurrent_reservations_cannot_overspend_budget(self):
        ledger = UsageLedger(10, 20)
        with ThreadPoolExecutor(max_workers=10) as pool:
            reservations = list(pool.map(
                lambda _: ledger.reserve("alice", "tenant-a", 4), range(10)
            ))
        self.assertEqual(sum(reservation is not None for reservation in reservations), 2)
        self.assertEqual(ledger.usage("alice", "tenant-a")["user_reserved"], 8)


class ScenarioTests(unittest.TestCase):
    def test_rate_denial_happens_before_quota_or_provider(self):
        result = run_scenario("burst")[2]
        self.assertEqual(result["reason"], "rate_limited")
        self.assertEqual(result["trace"]["quota"], "skipped")
        self.assertEqual(result["trace"]["provider"], "skipped")
        self.assertEqual(result["user_spent"], 2)

    def test_quota_denial_happens_before_provider(self):
        result = run_scenario("user-quota")[1]
        self.assertEqual(result["reason"], "quota_exceeded")
        self.assertEqual(result["trace"]["provider"], "skipped")
        self.assertIsNone(result["actual_units"])

    def test_weighted_and_refilled_scenarios(self):
        self.assertEqual(run_scenario("weighted")[1]["reason"], "rate_limited")
        self.assertEqual(run_scenario("refill")[1]["outcome"], "allowed")

    def test_unknown_scenario_is_rejected(self):
        with self.assertRaises(ValueError):
            run_scenario("arbitrary")


if __name__ == "__main__":
    unittest.main()
