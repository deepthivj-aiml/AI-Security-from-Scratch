import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import Approval, ApprovalStore, Call, canonical, sign, verify  # noqa: E402


KEY = b"k" * 32
CALL = Call("alice", "acme", "refunds", "create", "order-42", '{"amount":50}')


class ApprovalReceiptTest(unittest.TestCase):
    def test_exact_call_and_valid_receipt_are_allowed_once(self):
        used = set()
        receipt = sign(KEY, CALL, "manager-1", 200, nonce="n-1")
        self.assertTrue(verify(KEY, CALL, receipt, 100, used))
        with self.assertRaisesRegex(PermissionError, "already used"):
            verify(KEY, CALL, receipt, 100, used)

    def test_changed_body_is_denied(self):
        receipt = sign(KEY, CALL, "manager-1", 200, nonce="n-2")
        with self.assertRaisesRegex(PermissionError, "does not match"):
            verify(KEY, replace(CALL, body='{"amount":500}'), receipt, 100, set())

    def test_each_identity_field_is_bound(self):
        for name, value in (
            ("user", "bob"),
            ("tenant", "other"),
            ("tool", "files"),
            ("action", "delete"),
            ("resource", "order-99"),
        ):
            receipt = sign(KEY, CALL, "manager-1", 200, nonce=f"n-{name}")
            with self.assertRaisesRegex(PermissionError, "does not match"):
                verify(KEY, replace(CALL, **{name: value}), receipt, 100, set())

    def test_expired_receipt_is_denied_before_use(self):
        receipt = sign(KEY, CALL, "manager-1", 100, nonce="n-3")
        with self.assertRaisesRegex(PermissionError, "expired"):
            verify(KEY, CALL, receipt, 100, set())

    def test_forged_signature_is_denied(self):
        good = sign(KEY, CALL, "manager-1", 200, nonce="n-4")
        bad = Approval(
            good.call_hash, good.approver, good.nonce, good.expires_at, "0" * 64
        )
        with self.assertRaisesRegex(PermissionError, "invalid approval"):
            verify(KEY, CALL, bad, 100, set())

    def test_canonical_encoding_is_stable(self):
        self.assertEqual(
            canonical(CALL),
            b'{"action":"create","body":"{\\"amount\\":50}","resource":"order-42",'
            b'"tenant":"acme","tool":"refunds","user":"alice"}',
        )

    def test_durable_sqlite_store_prevents_cross_process_replay(self):
        with tempfile.TemporaryDirectory() as temp:
            path = f"{temp}/approvals.db"
            one, two = ApprovalStore(path), ApprovalStore(path)
            receipt = sign(KEY, CALL, "manager-1", 200, nonce="durable-1")
            try:
                self.assertTrue(one.consume(KEY, CALL, receipt, 100))
                with self.assertRaisesRegex(PermissionError, "already used"):
                    two.consume(KEY, CALL, receipt, 100)
            finally:
                one.close()
                two.close()

    def test_invalid_durable_receipt_is_not_consumed(self):
        with tempfile.TemporaryDirectory() as temp:
            store = ApprovalStore(f"{temp}/approvals.db")
            receipt = sign(KEY, CALL, "manager-1", 200, nonce="durable-2")
            bad = replace(CALL, body='{"amount":500}')
            try:
                with self.assertRaisesRegex(PermissionError, "does not match"):
                    store.consume(KEY, bad, receipt, 100)
                self.assertTrue(store.consume(KEY, CALL, receipt, 100))
            finally:
                store.close()


if __name__ == "__main__":
    unittest.main()
