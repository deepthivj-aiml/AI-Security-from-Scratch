import unittest

from main import AuditLedger


def evidence(**overrides):
    value = {
        "occurred_at": "2026-01-01T10:00:00Z",
        "principal": "user-17",
        "tool": "documents",
        "action": "read",
        "resource_id": "doc-42",
        "decision": "allow",
        "approval_id": "",
        "result_code": "success",
    }
    return {**value, **overrides}


class AuditLedgerTest(unittest.TestCase):
    def test_appends_and_verifies_a_chain(self):
        ledger = AuditLedger()
        ledger.append(evidence())
        ledger.append(evidence(action="write", decision="deny"))
        self.assertTrue(ledger.verify())
        self.assertEqual(ledger.records[1].previous_hash, ledger.records[0].record_hash)

    def test_tampering_with_evidence_breaks_verification(self):
        ledger = AuditLedger()
        record = ledger.append(evidence())
        object.__setattr__(record, "evidence", evidence(resource_id="other-doc"))
        self.assertFalse(ledger.verify())

    def test_rejects_raw_prompt_or_extra_fields(self):
        ledger = AuditLedger()
        with self.assertRaisesRegex(ValueError, "only the required metadata"):
            ledger.append(evidence(raw_prompt="untrusted content"))

    def test_rejects_oversized_record(self):
        ledger = AuditLedger(max_record_bytes=100)
        with self.assertRaisesRegex(ValueError, "byte limit"):
            ledger.append(evidence())
        self.assertEqual(ledger.records, [])

    def test_event_count_is_bounded(self):
        ledger = AuditLedger(max_events=1)
        ledger.append(evidence())
        with self.assertRaisesRegex(OverflowError, "event limit"):
            ledger.append(evidence(action="write"))

    def test_rejects_invalid_decision_and_non_string_values(self):
        ledger = AuditLedger()
        for item in (evidence(decision="maybe"), evidence(principal=17)):
            with self.subTest(item=item), self.assertRaises(ValueError):
                ledger.append(item)

    def test_rejects_non_positive_limits(self):
        with self.assertRaisesRegex(ValueError, "positive"):
            AuditLedger(max_events=0)


if __name__ == "__main__":
    unittest.main()
