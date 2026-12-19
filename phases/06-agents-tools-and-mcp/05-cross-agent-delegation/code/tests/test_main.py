import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import Principal, delegate, receive  # noqa: E402

SECRET = b"secret"
ROOT = Principal("alice", "acme", frozenset({"docs:read", "files:read"}))
AGENTS = {"summarizer", "reviewer"}


class DelegationTest(unittest.TestCase):
    def test_scopes_only_narrow_or_repeat_never_widen(self):
        receipt = delegate(ROOT, "summarizer", {"docs:read", "admin"}, AGENTS, secret=SECRET)
        self.assertEqual(receipt.scopes, frozenset({"docs:read"}))
        self.assertEqual(receive(receipt, "summarizer", SECRET).user, "alice")

    def test_request_with_no_parent_scope_denied(self):
        with self.assertRaisesRegex(PermissionError, "cannot add authority"):
            delegate(ROOT, "summarizer", {"refunds:create"}, AGENTS, secret=SECRET)

    def test_unregistered_or_wrong_target_denied(self):
        with self.assertRaisesRegex(PermissionError, "not registered"):
            delegate(ROOT, "unknown", {"docs:read"}, AGENTS, secret=SECRET)
        receipt = delegate(ROOT, "summarizer", {"docs:read"}, AGENTS, secret=SECRET)
        with self.assertRaisesRegex(PermissionError, "different agent"):
            receive(receipt, "reviewer", SECRET)

    def test_hop_budget_is_enforced(self):
        almost = Principal("alice", "acme", frozenset({"docs:read"}), hops=3)
        with self.assertRaisesRegex(PermissionError, "hop budget"):
            delegate(almost, "reviewer", {"docs:read"}, AGENTS, secret=SECRET)

    def test_tampered_scopes_or_tenant_denied(self):
        receipt = delegate(ROOT, "summarizer", {"docs:read"}, AGENTS, secret=SECRET)
        for changed in (
            replace(receipt, scopes=frozenset({"files:read"})),
            replace(receipt, tenant="other"),
        ):
            with self.assertRaisesRegex(PermissionError, "invalid"):
                receive(changed, "summarizer", SECRET)

    def test_wrong_signing_key_denied(self):
        receipt = delegate(ROOT, "summarizer", {"docs:read"}, AGENTS, secret=SECRET)
        with self.assertRaisesRegex(PermissionError, "invalid"):
            receive(receipt, "summarizer", b"wrong")


if __name__ == "__main__":
    unittest.main()
