import json
import sys
import unittest

sys.dont_write_bytecode = True
from firewall import authorize, issue_approval, parse_call  # noqa: E402

READ = parse_call(json.dumps({
    "user": "alice", "tool": "files", "action": "read",
    "resource": "notes.txt", "body": "",
}))
WRITE = parse_call(json.dumps({
    "user": "alice", "tool": "files", "action": "write",
    "resource": "notes.txt", "body": "hello",
}))


class StageTwoTest(unittest.TestCase):
    def test_known_read_allowed_by_trusted_permission(self):
        self.assertEqual(authorize(READ, {"files:read"}, {"files"}), (True, "ok"))

    def test_unknown_tool_action_and_permission_denied(self):
        self.assertFalse(authorize(READ, {"files:read"}, {"shell"})[0])
        unknown = READ.__class__(**{**READ.__dict__, "action": "chmod"})
        self.assertFalse(authorize(unknown, {"files:chmod"}, {"files"})[0])
        self.assertFalse(authorize(READ, set(), {"files"})[0])

    def test_sensitive_action_requires_approval(self):
        self.assertEqual(
            authorize(WRITE, {"files:write"}, {"files"}),
            (False, "approval required"),
        )


if __name__ == "__main__":
    unittest.main()
