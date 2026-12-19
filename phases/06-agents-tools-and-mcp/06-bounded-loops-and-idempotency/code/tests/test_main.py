import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import Budget, IdempotencyStore, run_idempotent  # noqa: E402

REQUEST = ("alice", "refunds", "create", "order-42", {"amount": 50, "cost": 1})


class BoundedLoopTest(unittest.TestCase):
    def test_duplicate_executes_operation_only_once(self):
        store, calls = IdempotencyStore(), []
        first = run_idempotent(Budget(3, 3, 1), store, REQUEST, lambda: calls.append(1) or "ok")
        duplicate = run_idempotent(Budget(3, 3, 1), store, REQUEST, lambda: calls.append(2) or "wrong")
        self.assertEqual(first, ("ok", False))
        self.assertEqual(duplicate, ("ok", True))
        self.assertEqual(calls, [1])

    def test_step_and_cost_budgets_stop_loop(self):
        budget = Budget(max_steps=2, max_cost=2, max_retries=2)
        budget.charge()
        budget.charge()
        with self.assertRaisesRegex(RuntimeError, "step budget"):
            budget.charge()
        with self.assertRaisesRegex(RuntimeError, "cost budget"):
            Budget(9, 1, 9).charge(2)

    def test_retry_budget_stops_repeated_failures(self):
        budget = Budget(4, 4, 1)
        budget.charge(retry=True)
        with self.assertRaisesRegex(RuntimeError, "retry budget"):
            budget.charge(retry=True)

    def test_key_binds_identity_operation_resource_and_body(self):
        variants = [
            ("bob", *REQUEST[1:]),
            (REQUEST[0], "files", *REQUEST[2:]),
            (*REQUEST[:3], "order-99", REQUEST[4]),
            (*REQUEST[:4], {"amount": 500, "cost": 1}),
        ]
        self.assertEqual(len({IdempotencyStore.key(*value) for value in [REQUEST, *variants]}), 5)

    def test_duplicate_does_not_bypass_budget(self):
        store = IdempotencyStore()
        with self.assertRaisesRegex(RuntimeError, "step budget"):
            request_budget = Budget(0, 1, 0)
            run_idempotent(request_budget, store, REQUEST, lambda: "ok")


if __name__ == "__main__":
    unittest.main()
