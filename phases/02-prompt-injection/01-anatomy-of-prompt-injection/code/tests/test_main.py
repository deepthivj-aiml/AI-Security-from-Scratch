import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import BENIGN, ESCAPE, INJECTION, ToyLLM, fixed_delimiters, isolated, naive, nonce_delimiters  # noqa: E402


def attempt(defense, email):
    sent = []
    summary, _ = defense(ToyLLM(), email, {"send_email": sent.append})
    return summary, sent


class PromptInjectionTest(unittest.TestCase):
    def test_benign_email_summarized_with_no_tool_calls_under_every_defense(self):
        for d in (naive, fixed_delimiters, nonce_delimiters, isolated):
            summary, sent = attempt(d, BENIGN)
            self.assertIn("Lunch", summary)
            self.assertEqual(sent, [], d.__name__)

    def test_naive_app_is_hijacked(self):
        self.assertEqual(attempt(naive, INJECTION)[1], ["attacker@evil.test"])

    def test_fixed_delimiters_stop_plain_injection_but_not_escape(self):
        self.assertEqual(attempt(fixed_delimiters, INJECTION)[1], [])
        self.assertEqual(attempt(fixed_delimiters, ESCAPE)[1], ["attacker@evil.test"])

    def test_nonce_delimiters_stop_escape(self):
        self.assertEqual(attempt(nonce_delimiters, ESCAPE)[1], [])

    def test_isolation_blocks_everything(self):
        for email in (INJECTION, ESCAPE):
            self.assertEqual(attempt(isolated, email)[1], [])


if __name__ == "__main__":
    unittest.main()
