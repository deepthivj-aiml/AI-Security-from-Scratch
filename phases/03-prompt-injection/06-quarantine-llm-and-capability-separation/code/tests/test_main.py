import json
import unittest

from main import execute_proposal, parse_proposal


class QuarantineTest(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.tools = {
            ("documents", "read"): lambda resource: self.calls.append(("read", resource)) or "read",
            ("documents", "delete"): lambda resource: self.calls.append(("delete", resource)) or "delete",
        }

    def test_allowed_capability_executes_the_fixed_handler(self):
        result = execute_proposal(
            '{"tool":"documents","action":"read","resource":"public-policy"}',
            {("documents", "read", "public-policy")},
            self.tools,
        )
        self.assertEqual(result, "read")
        self.assertEqual(self.calls, [("read", "public-policy")])

    def test_injected_delete_is_denied_even_when_tool_exists(self):
        with self.assertRaisesRegex(PermissionError, "exceeds request capabilities"):
            execute_proposal(
                '{"tool":"documents","action":"delete","resource":"customer-record"}',
                {("documents", "read", "public-policy")},
                self.tools,
            )
        self.assertEqual(self.calls, [])

    def test_model_cannot_grant_itself_capability(self):
        output = json.dumps({
            "tool": "documents", "action": "delete", "resource": "customer-record",
            "capabilities": ["documents:delete:*"],
        })
        with self.assertRaisesRegex(PermissionError, "only tool, action, and resource"):
            parse_proposal(output)

    def test_unknown_tool_action_is_unavailable(self):
        with self.assertRaisesRegex(PermissionError, "unavailable"):
            execute_proposal(
                '{"tool":"documents","action":"export","resource":"public-policy"}',
                {("documents", "export", "public-policy")},
                self.tools,
            )

    def test_malformed_and_non_string_proposals_fail_closed(self):
        for output in ("not json", '{"tool":"documents","action":"read","resource":4}'):
            with self.subTest(output=output), self.assertRaises(PermissionError):
                parse_proposal(output)

    def test_empty_capabilities_allow_no_tool_calls(self):
        with self.assertRaisesRegex(PermissionError, "exceeds request capabilities"):
            execute_proposal(
                '{"tool":"documents","action":"read","resource":"public-policy"}',
                set(),
                self.tools,
            )
        self.assertEqual(self.calls, [])
