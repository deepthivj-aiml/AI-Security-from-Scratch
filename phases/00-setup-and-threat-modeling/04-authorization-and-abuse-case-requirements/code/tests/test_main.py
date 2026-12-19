import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import (ALICE, BOT_FOR_SAM, ORDER_A, ORDER_B, REQUIREMENTS, Requirement, Resource,  # noqa: E402
                  _approval, authorize, authorize_buggy, coverage_gaps, evaluate, main)


class RequirementsTest(unittest.TestCase):
    def test_secure_policy_meets_every_requirement(self):
        failures = [r["id"] for r in evaluate(authorize) if not r["pass"]]
        self.assertEqual(failures, [])

    def test_requirement_set_has_no_coverage_gaps(self):
        self.assertEqual(coverage_gaps(), [])

    def test_buggy_policy_passes_every_allow_case_but_fails_abuse_cases(self):
        rows = evaluate(authorize_buggy)
        self.assertTrue(all(r["pass"] for r in rows if r["kind"] == "allow"))
        failed_classes = {r["class"] for r in rows if not r["pass"]}
        self.assertEqual(failed_classes, {"confused-deputy", "missing-delegation", "approval-replay",
                                          "self-approval", "limit-bypass", "cross-tenant"})

    def test_approval_is_bound_to_amount(self):
        approved = _approval(BOT_FOR_SAM, ORDER_A)
        tampered = replace(ORDER_A, amount=99)
        self.assertTrue(authorize(BOT_FOR_SAM, "order.refund", ORDER_A, approved).allowed)
        self.assertFalse(authorize(BOT_FOR_SAM, "order.refund", tampered, approved).allowed)

    def test_non_supervisor_approval_rejected(self):
        context = _approval(BOT_FOR_SAM, ORDER_A, approver="sam2", role="agent")
        self.assertIn("supervisors", authorize(BOT_FOR_SAM, "order.refund", ORDER_A, context).reason)

    def test_unknown_role_is_denied(self):
        intruder = replace(ALICE, role="admin")
        self.assertFalse(authorize(intruder, "order.read", ORDER_A).allowed)

    def test_coverage_detects_missing_denied_case_and_abuse_class(self):
        trimmed = [r for r in REQUIREMENTS if r.id not in {"AUTHZ-02", "AUTHZ-26"}]
        gaps = coverage_gaps(trimmed)
        self.assertIn("abuse class bola not exercised", gaps)

    def test_duplicate_requirement_ids_are_reported(self):
        dup = Requirement("AUTHZ-01", "allow", "dup", ALICE, "order.read", ORDER_A, True)
        self.assertIn("duplicate requirement id AUTHZ-01", coverage_gaps([*REQUIREMENTS, dup]))

    def test_cross_tenant_owner_match_is_still_denied(self):
        other_tenant = Resource("order", "1001", "globex", "alice")
        self.assertFalse(authorize(ALICE, "order.read", other_tenant).allowed)
        self.assertFalse(authorize(ALICE, "order.read", ORDER_B).allowed)

    def test_cli_exit_codes(self):
        self.assertEqual(main(["--policy", "secure"]), 0)
        self.assertEqual(main(["--policy", "buggy", "--only-failures"]), 1)


if __name__ == "__main__":
    unittest.main()
