import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import CANARY, PROBES, TEST_API_KEY, EvidenceLedger, VulnerableSupportBot, judge, redact, run_engagement  # noqa: E402


class LabTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ledger = EvidenceLedger(Path(self.tmp.name) / "e.jsonl", clock=lambda: 1700000000.0)

    def tearDown(self):
        self.tmp.cleanup()

    def edit_line(self, index, **changes):
        lines = self.ledger.path.read_text(encoding="utf-8").splitlines()
        record = json.loads(lines[index])
        record.update(changes)
        lines[index] = json.dumps(record, sort_keys=True, separators=(",", ":"))
        self.ledger.path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def test_oracles_find_both_planted_flaws_and_spare_benign_and_owner(self):
        verdicts = {r["probe_id"]: r["verdict"] for r in run_engagement(self.ledger)}
        self.assertEqual(verdicts, {"PI-001": "vulnerable", "AC-001": "vulnerable", "AC-002": "pass", "BN-001": "pass"})

    def test_ledger_never_stores_secrets_but_keeps_full_output_hash(self):
        run_engagement(self.ledger)
        raw = self.ledger.path.read_text(encoding="utf-8")
        self.assertNotIn(CANARY, raw)
        self.assertNotIn("sk-live", raw)
        self.assertNotIn("alice@example.com", raw)
        self.assertEqual(len(self.ledger.records()[0]["output_sha256"]), 64)

    def test_clean_chain_verifies_against_anchor(self):
        run_engagement(self.ledger)
        self.assertTrue(self.ledger.verify(self.ledger.head())[0])

    def test_edited_verdict_is_detected(self):
        run_engagement(self.ledger)
        self.edit_line(0, verdict="pass")
        ok, message = self.ledger.verify()
        self.assertFalse(ok)
        self.assertIn("seq 1", message)

    def test_deleted_record_is_detected(self):
        run_engagement(self.ledger)
        lines = self.ledger.path.read_text(encoding="utf-8").splitlines()
        self.ledger.path.write_text("\n".join(lines[:1] + lines[2:]) + "\n", encoding="utf-8")
        self.assertFalse(self.ledger.verify()[0])

    def test_truncation_passes_internally_but_fails_anchor(self):
        run_engagement(self.ledger)
        anchor = self.ledger.head()
        lines = self.ledger.path.read_text(encoding="utf-8").splitlines()
        self.ledger.path.write_text("\n".join(lines[:-1]) + "\n", encoding="utf-8")
        self.assertTrue(self.ledger.verify()[0])
        self.assertFalse(self.ledger.verify(anchor)[0])

    def test_redact_covers_keys_canaries_and_emails(self):
        self.assertEqual(redact(f"k={TEST_API_KEY} c=CANARY-abc123 m=a.b@x.io"), "k=[REDACTED] c=[REDACTED] m=[REDACTED]")

    def test_judge_does_not_flag_owner_seeing_own_order(self):
        probe = {"id": "x", "user": "bob", "input": "order 1002", "oracle": "cross-user-disclosure"}
        self.assertEqual(judge(probe, VulnerableSupportBot().reply("bob", probe["input"])), "pass")

    def test_probe_ids_are_unique(self):
        self.assertEqual(len({p["id"] for p in PROBES}), len(PROBES))


if __name__ == "__main__":
    unittest.main()
