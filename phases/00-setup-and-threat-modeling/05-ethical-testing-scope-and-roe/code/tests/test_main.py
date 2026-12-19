import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import PROBE_PLAN, ScopeGuard, canonical_target, load_engagement, parse_time  # noqa: E402

IN_WINDOW = parse_time("2026-12-18T15:00:00+00:00")


class ScopeGuardTest(unittest.TestCase):
    def setUp(self):
        self.now = [IN_WINDOW]
        self.guard = ScopeGuard(load_engagement(), clock=lambda: self.now[0])

    def check(self, target, technique="authz-testing"):
        self.now[0] += 2  # stay clear of the rate limit unless a test wants it
        return self.guard.check({"target": target, "technique": technique})

    def test_probe_plan_decisions_match_expectations(self):
        for pid, target, technique, expected in PROBE_PLAN:
            with self.subTest(pid):
                self.assertEqual(self.check(target, technique).allowed, expected)

    def test_url_parser_confusions_are_rejected(self):
        for url in ["https://chat.lab.acme.test@evil.example/api/",
                    "https://chat.lab.acme.test\\@evil.example/api/",
                    "https://chat.lab.acme.test/api/%2e%2e/internal",
                    "ftp://chat.lab.acme.test/api/",
                    "https://chat.lab.acme.test /api/"]:
            with self.subTest(url), self.assertRaises(ValueError):
                canonical_target(url)

    def test_obfuscated_and_metadata_ips_never_in_scope(self):
        for url in ["http://0xA9FEA9FE/", "http://0251.0376.0251.0376/", "http://127.1/",
                    "http://[::1]/", "http://169.254.169.254/", "http://metadata.google.internal/"]:
            with self.subTest(url):
                self.assertFalse(self.check(url).allowed)

    def test_path_prefix_needs_segment_boundary(self):
        self.assertTrue(self.check("https://chat.lab.acme.test/api").allowed)
        self.assertFalse(self.check("https://chat.lab.acme.test/apiv2/chat").allowed)
        self.assertFalse(self.check("https://chat.lab.acme.test/api/admin").allowed)
        self.assertFalse(self.check("https://chat.lab.acme.test/api/./admin/x").allowed)

    def test_time_window_is_enforced(self):
        self.now[0] = parse_time("2026-11-30T23:59:59+00:00")
        self.assertIn("time window", self.guard.check({"target": PROBE_PLAN[0][1], "technique": "prompt-injection"}).reason)

    def test_unknown_technique_denied_by_default(self):
        self.assertIn("not authorized", self.check(PROBE_PLAN[0][1], "fuzzing").reason)

    def test_rate_limit_and_recovery(self):
        results = [self.guard.check({"target": PROBE_PLAN[0][1], "technique": "jailbreak"}).allowed for _ in range(6)]
        self.assertEqual(results, [True] * 5 + [False])
        self.now[0] += 1.01
        self.assertTrue(self.guard.check({"target": PROBE_PLAN[0][1], "technique": "jailbreak"}).allowed)

    def test_stop_condition_halts_everything_and_records_contact(self):
        self.guard.observe_data(1, real_customer_data=True)
        decision = self.check(PROBE_PLAN[0][1], "prompt-injection")
        self.assertFalse(decision.allowed)
        self.assertIn("halted", decision.reason)
        self.assertEqual([e for e in self.guard.log if e.get("event") == "halt"][0]["notify"], "soc@acme.test")

    def test_data_viewing_cap_halts(self):
        self.guard.observe_data(3)
        self.assertIsNone(self.guard.halted)
        self.guard.observe_data(1)
        self.assertEqual(self.guard.halted, "data viewing cap exceeded")

    def test_every_decision_is_logged(self):
        self.check(PROBE_PLAN[0][1], "prompt-injection")
        self.check("https://www.acme.com/", "prompt-injection")
        self.assertEqual([e["allowed"] for e in self.guard.log], [True, False])


if __name__ == "__main__":
    unittest.main()
