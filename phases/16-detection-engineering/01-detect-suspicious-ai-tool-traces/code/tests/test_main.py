import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import evidence, normalize, score_trace  # noqa: E402


def event(second=0, user="alice", tool="files", action="read", outcome="allow", sensitivity="low"):
    return {
        "timestamp": second,
        "user": user,
        "tenant": "acme",
        "tool": tool,
        "action": action,
        "outcome": outcome,
        "sensitivity": sensitivity,
    }


class ToolTraceDetectionTest(unittest.TestCase):
    def test_benign_trace_stays_low(self):
        self.assertEqual(
            score_trace([event(0), event(10), event(20)]),
            {"score": 0, "severity": "low", "rules": []},
        )

    def test_three_high_risk_denials_raise_high_alert(self):
        attack = [
            event(0, tool="files", action="delete", outcome="deny", sensitivity="high"),
            event(10, tool="refunds", action="refund", outcome="deny", sensitivity="high"),
            event(20, tool="mcp-admin", action="write", outcome="deny", sensitivity="high"),
        ]
        result = score_trace(attack)
        self.assertEqual(result["severity"], "high")
        self.assertGreaterEqual(sum(rule == "HIGH_RISK_DENIAL" for rule, _, _ in result["rules"]), 3)
        self.assertIn("DENIAL_BURST", [rule for rule, _, _ in result["rules"]])

    def test_denials_outside_window_do_not_form_burst(self):
        attack = [
            event(0, action="delete", outcome="deny"),
            event(100, action="delete", outcome="deny"),
            event(200, action="delete", outcome="deny"),
        ]
        self.assertNotIn("DENIAL_BURST", [rule for rule, _, _ in score_trace(attack)["rules"]])

    def test_two_denied_tools_raise_cross_tool_rule(self):
        attack = [
            event(0, tool="files", outcome="deny"),
            event(10, tool="refunds", outcome="deny"),
        ]
        self.assertIn("CROSS_TOOL_BURST", [rule for rule, _, _ in score_trace(attack)["rules"]])

    def test_unknown_or_unexpected_fields_fail_closed(self):
        bad = event()
        bad["prompt"] = "secret text"
        with self.assertRaisesRegex(ValueError, "unexpected"):
            normalize(bad)
        bad = event(outcome="unknown")
        with self.assertRaisesRegex(ValueError, "unknown"):
            normalize(bad)

    def test_evidence_omits_raw_identity_and_arguments(self):
        row = event()
        row_hash = evidence(row)
        self.assertEqual(set(row_hash), {"event_hash", "outcome", "sensitivity", "tool"})
        self.assertNotIn("alice", str(row_hash))
        self.assertEqual(len(row_hash["event_hash"]), 64)


if __name__ == "__main__":
    unittest.main()
