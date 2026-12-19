import json
import sys
import unittest
from dataclasses import replace

sys.dont_write_bytecode = True
from firewall import authorize, issue_approval, parse_call  # noqa: E402

KEY = b"k" * 32
CALL = parse_call(json.dumps({
    "user": "alice", "tool": "files", "action": "write",
    "resource": "notes.txt", "body": "hello",
}))


class StageThreeTest(unittest.TestCase):
    def test_exact_receipt_is_consumed_once(self):
        used = set()
        receipt = issue_approval(KEY, CALL, 200, "r-1")
        args = (CALL, {"files:write"}, {"files"}, receipt, used, KEY, 100)
        self.assertEqual(authorize(*args), (True, "ok"))
        self.assertEqual(authorize(*args)[1], "approval already used")

    def test_changed_call_expired_and_forged_denied(self):
        used = set()
        expired = issue_approval(KEY, CALL, 100, "expired")
        self.assertEqual(authorize(CALL, {"files:write"}, {"files"}, expired, used, KEY, 100)[1],
                         "approval expired")
        receipt = issue_approval(KEY, CALL, 200, "r-2")
        changed = replace(CALL, body="changed")
        self.assertEqual(authorize(changed, {"files:write"}, {"files"}, receipt, used, KEY, 100)[1],
                         "approval does not match call")
        forged = replace(receipt, signature="0" * 64)
        self.assertEqual(authorize(CALL, {"files:write"}, {"files"}, forged, used, KEY, 100)[1],
                         "invalid approval signature")


if __name__ == "__main__":
    unittest.main()
