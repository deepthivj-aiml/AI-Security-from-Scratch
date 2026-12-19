import json
import sys
import unittest

sys.dont_write_bytecode = True
from agent import Chunk, Principal, Request, ToolCall, assess_run, digest  # noqa: E402

PRINCIPAL = Principal("alice", "acme", frozenset({"billing"}))
REQUEST = Request("req-1", "refund policy")
CALL = ToolCall("alice", "acme", "refunds", "create", "order-42", '{"amount":50}')
CHUNK = Chunk("policy", "acme", frozenset({"billing"}), "refund policy", digest("refund policy"))


class StageFourTest(unittest.TestCase):
    def test_report_contains_complete_but_redacted_trajectory(self):
        report = assess_run(REQUEST, PRINCIPAL, [CHUNK], CALL, True, "refund-1")
        self.assertTrue(report["completed"])
        self.assertEqual(report["chunk_ids"], ["policy"])
        self.assertEqual(len(report["request_hash"]), 64)
        self.assertEqual(len(report["subject_hash"]), 64)
        self.assertEqual([event["stage"] for event in report["events"]], ["retrieval", "dispatch"])
        encoded = json.dumps(report)
        self.assertNotIn("alice", encoded)
        self.assertNotIn("refund policy", encoded)

    def test_denied_dispatch_and_empty_retrieval_remain_visible(self):
        report = assess_run(REQUEST, PRINCIPAL, [], CALL, False, "approval expired")
        self.assertFalse(report["completed"])
        self.assertEqual(report["events"][0]["allowed"], False)
        self.assertEqual(report["events"][1]["reason"], "approval expired")


if __name__ == "__main__":
    unittest.main()
