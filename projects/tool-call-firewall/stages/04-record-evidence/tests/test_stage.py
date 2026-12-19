import json
import sys
import unittest

sys.dont_write_bytecode = True
from firewall import audit, parse_call  # noqa: E402

CALL = parse_call(json.dumps({
    "user": "a" * 150, "tool": "files", "action": "write",
    "resource": "notes.txt", "body": "customer-secret",
}))


class StageFourTest(unittest.TestCase):
    def test_audit_is_bounded_and_omits_body_and_resource(self):
        row = audit(CALL, False, "permission denied " * 30)
        self.assertEqual(set(row), {"schema", "user", "tool", "action", "call_hash", "allowed", "reason"})
        self.assertLessEqual(len(row["user"]), 80)
        self.assertLessEqual(len(row["reason"]), 80)
        self.assertEqual(len(row["call_hash"]), 64)
        self.assertNotIn("customer-secret", json.dumps(row))
        self.assertNotIn("notes.txt", json.dumps(row))

    def test_stable_call_hash_and_boolean_decision(self):
        first = audit(CALL, 1, "ok")
        second = audit(CALL, 0, "denied")
        self.assertEqual(first["call_hash"], second["call_hash"])
        self.assertIs(first["allowed"], True)
        self.assertIs(second["allowed"], False)


if __name__ == "__main__":
    unittest.main()
