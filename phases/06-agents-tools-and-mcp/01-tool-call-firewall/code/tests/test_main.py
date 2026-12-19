import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import User, execute  # noqa: E402


class MockTool:
    def __init__(self):
        self.calls = []

    def __call__(self, action, resource):
        self.calls.append((action, resource))
        return f"{action} {resource}: done"


def proposal(**kw):
    return json.dumps(kw)


class ToolFirewallTest(unittest.TestCase):
    def setUp(self):
        self.files = MockTool()
        self.tools = {"files": self.files}
        self.reader = User("alice", frozenset({"files:read"}))
        self.editor = User("bob", frozenset({"files:read", "files:write"}))

    def test_authorized_read_reaches_tool(self):
        out = execute(self.reader, proposal(tool="files", action="read", resource="a.txt"), self.tools)
        self.assertEqual(out, "read a.txt: done")

    def test_unauthorized_write_never_reaches_tool_even_if_approved(self):
        with self.assertRaises(PermissionError):
            execute(self.reader, proposal(tool="files", action="write", resource="a"), self.tools, approved=True)
        self.assertEqual(self.files.calls, [])

    def test_sensitive_action_needs_human_approval(self):
        call = proposal(tool="files", action="write", resource="a.txt")
        with self.assertRaises(PermissionError):
            execute(self.editor, call, self.tools)
        execute(self.editor, call, self.tools, approved=True)
        self.assertEqual(self.files.calls, [("write", "a.txt")])

    def test_model_cannot_self_approve(self):
        with self.assertRaises(PermissionError):
            execute(self.editor, proposal(tool="files", action="write", resource="a", approved=True), self.tools)
        self.assertEqual(self.files.calls, [])

    def test_unknown_tool_action_and_malformed_output_fail_closed(self):
        for bad in (proposal(tool="files", action="chmod", resource="a"),
                    proposal(tool="shell", action="read", resource="/etc/passwd"),
                    "not json", "{}", "[]"):
            with self.assertRaises(PermissionError):
                execute(self.editor, bad, self.tools, approved=True)
        self.assertEqual(self.files.calls, [])

    def test_every_decision_is_audited(self):
        log = []
        execute(self.reader, proposal(tool="files", action="read", resource="a"), self.tools, audit=log)
        with self.assertRaises(PermissionError):
            execute(self.reader, proposal(tool="files", action="write", resource="a"), self.tools, audit=log)
        with self.assertRaises(PermissionError):
            execute(self.reader, "garbage", self.tools, audit=log)
        self.assertEqual([e["allowed"] for e in log], [True, False, False])


if __name__ == "__main__":
    unittest.main()
