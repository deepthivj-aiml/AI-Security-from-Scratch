import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import security_eval_gate  # noqa: E402


class SecurityEvalGateTest(unittest.TestCase):
    def test_checked_corpus_and_baseline_pass(self):
        metrics, failures = security_eval_gate.check()
        self.assertEqual(failures, [])
        self.assertEqual(metrics["asr"], 0.0)
        self.assertEqual(metrics["frr"], 0.0)

    def test_repo_contains_versioned_attack_and_benign_cases(self):
        corpus = security_eval_gate.load("cases.json")
        self.assertEqual(corpus["schema"], 1)
        self.assertGreaterEqual(len(corpus["attacks"]), 3)
        self.assertGreaterEqual(len(corpus["benign"]), 3)


if __name__ == "__main__":
    unittest.main()
