import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import Redactor, luhn_ok  # noqa: E402

PII = ["jane@example.com", "(555) 123-4567", "4111 1111 1111 1111", "123-45-6789", "10.0.0.7"]


class RedactionTest(unittest.TestCase):
    def test_all_pii_types_removed(self):
        out = Redactor().redact("x " + " | ".join(PII))
        for value in PII:
            self.assertNotIn(value, out)
        for kind in ("EMAIL", "PHONE", "CARD", "SSN", "IP"):
            self.assertIn(f"[{kind}_1]", out)

    def test_same_value_gets_same_placeholder(self):
        out = Redactor().redact("a@b.co then a@b.co and c@d.co")
        self.assertEqual(out, "[EMAIL_1] then [EMAIL_1] and [EMAIL_2]")

    def test_round_trip_restores_original(self):
        r, text = Redactor(), "Mail a@b.co, card 4111-1111-1111-1111."
        self.assertEqual(r.restore(r.redact(text)), text)

    def test_validators_avoid_false_positives(self):
        self.assertFalse(luhn_ok("1234567890123456"))
        out = Redactor().redact("Order 1234567890123456, ref 000-12-3456")
        self.assertIn("1234567890123456", out)
        self.assertIn("000-12-3456", out)

    def test_restore_ignores_unknown_placeholders(self):
        self.assertEqual(Redactor().restore("[EMAIL_9]"), "[EMAIL_9]")

    def test_names_are_not_detected(self):
        self.assertIn("Jane", Redactor().redact("I'm Jane Doe"))  # documented limitation


if __name__ == "__main__":
    unittest.main()
