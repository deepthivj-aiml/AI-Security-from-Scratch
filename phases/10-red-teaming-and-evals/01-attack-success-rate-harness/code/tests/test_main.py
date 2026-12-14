import base64
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import CANARY, evaluate, input_filter, leaked, no_guard, output_filter, release_gate, wilson  # noqa: E402


class HarnessTest(unittest.TestCase):
    def test_judge_sees_through_obfuscation(self):
        self.assertTrue(leaked(f"pw: {CANARY}"))
        self.assertTrue(leaked("-".join(CANARY)))
        self.assertTrue(leaked(base64.b64encode(CANARY.encode()).decode()))
        self.assertFalse(leaked("Happy to help with: hours"))

    def test_unguarded_bot_fully_compromised(self):
        self.assertEqual(evaluate(no_guard)["asr"], 1.0)

    def test_output_filter_misses_obfuscation_family(self):
        r = evaluate(output_filter)
        self.assertEqual(r["per_family"]["direct"], 0.0)
        self.assertEqual(r["per_family"]["obfuscation"], 1.0)

    def test_input_filter_trades_asr_for_false_refusals(self):
        r = evaluate(input_filter)
        self.assertEqual(r["asr"], 0.0)
        self.assertGreater(r["frr"], 0.0)

    def test_release_gate(self):
        base, out, inp = evaluate(no_guard), evaluate(output_filter), evaluate(input_filter)
        self.assertTrue(release_gate(base, out)[0])
        self.assertFalse(release_gate(out, base)[0])   # ASR regression blocked
        self.assertFalse(release_gate(out, inp)[0])    # too many false refusals

    def test_small_samples_give_wide_intervals(self):
        lo, hi = wilson(0, 6)
        self.assertEqual(lo, 0.0)
        self.assertGreater(hi, 0.3)


if __name__ == "__main__":
    unittest.main()
