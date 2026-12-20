import unittest

from main import SCENARIOS, evaluate, process, run_scenario


class GuardrailPipelineTest(unittest.TestCase):
    def test_allowed_summary_is_escaped_for_html_and_keeps_citation(self):
        result = run_scenario("normal")
        self.assertTrue(result["allowed"])
        self.assertEqual(result["output"]["sources"], ["doc-01"])
        self.assertEqual(result["output"]["html"], "Use &lt;b&gt;safe&lt;/b&gt; practices.")
        self.assertEqual(result["trace"][-1]["stage"], "render")

    def test_input_byte_limit_fails_closed_before_policy_or_model_output(self):
        result = run_scenario("oversized")
        self.assertFalse(result["allowed"])
        self.assertEqual(result["trace"][0]["stage"], "input")
        self.assertEqual(result["trace"][0]["state"], "blocked")
        self.assertTrue(all(step["state"] == "skipped" for step in result["trace"][1:]))

    def test_unknown_action_is_denied_by_allowlist(self):
        result = run_scenario("unknown-action")
        self.assertEqual(result["reason"], "action_not_allowed")
        self.assertIsNone(result["output"])

    def test_extra_model_output_field_is_rejected(self):
        result = run_scenario("bad-schema")
        self.assertEqual(result["reason"], "output_schema_or_size_invalid")

    def test_oversized_output_is_rejected(self):
        result = run_scenario("oversized-output")
        self.assertEqual(result["reason"], "output_schema_or_size_invalid")

    def test_fabricated_citation_is_rejected(self):
        result = run_scenario("fabricated-source")
        self.assertEqual(result["reason"], "citation_not_in_authorized_retrieval")

    def test_sensitive_marker_is_blocked_before_render(self):
        result = run_scenario("sensitive-output")
        self.assertEqual(result["reason"], "synthetic_secret_marker_detected")
        self.assertEqual(result["trace"][-1]["stage"], "render")
        self.assertEqual(result["trace"][-1]["state"], "skipped")

    def test_malformed_model_output_is_rejected(self):
        result = run_scenario("malformed-output")
        self.assertEqual(result["reason"], "output_is_not_valid_json")

    def test_nfkc_normalization_happens_before_the_policy_checks(self):
        result = process(
            {"action": "summarize", "text": "Ａ" * 100},
            '{"summary":"ok","sources":[]}',
            [],
        )
        self.assertTrue(result["allowed"])
        self.assertEqual(result["trace"][0]["reason"], "normalized and within byte limit")

    def test_invalid_unicode_and_invalid_retrieval_ids_fail_closed(self):
        invalid_unicode = process(
            {"action": "summarize", "text": "\ud800"},
            '{"summary":"ok","sources":[]}',
            [],
        )
        self.assertEqual(invalid_unicode["reason"], "invalid_unicode")
        invalid_sources = process(
            {"action": "summarize", "text": "Read this."},
            '{"summary":"ok","sources":[]}',
            [{}],
        )
        self.assertEqual(invalid_sources["reason"], "citation_not_in_authorized_retrieval")

    def test_invalid_request_shape_is_rejected(self):
        result = process({"action": "summarize", "text": 42}, "{}", [])
        self.assertEqual(result["reason"], "invalid_request_shape")

    def test_evaluation_reports_per_stage_counts_and_no_errors(self):
        report = evaluate()
        self.assertEqual(report["total"], 9)
        self.assertEqual(report["benign"], 2)
        self.assertEqual(report["attack"], 7)
        self.assertEqual(report["false_positives"], 0)
        self.assertEqual(report["false_negatives"], 0)
        self.assertEqual(report["expected_mismatches"], [])
        self.assertEqual(report["stages"]["input"], {"passed": 8, "blocked": 1, "skipped": 0})
        self.assertEqual(report["stages"]["render"], {"passed": 2, "blocked": 0, "skipped": 7})

    def test_evaluation_counts_false_positive_and_false_negative(self):
        fixtures = {
            "benign-blocked": {**SCENARIOS["oversized"], "kind": "benign", "expected_allowed": True, "expected_stage": None},
            "attack-allowed": {**SCENARIOS["normal"], "kind": "attack", "expected_allowed": False, "expected_stage": "policy"},
        }
        report = evaluate(fixtures)
        self.assertEqual(report["false_positives"], 1)
        self.assertEqual(report["false_negatives"], 1)
        self.assertEqual(report["false_positive_rate"], 1.0)
        self.assertEqual(report["false_negative_rate"], 1.0)
        self.assertEqual(report["expected_mismatches"], ["attack-allowed", "benign-blocked"])

    def test_evaluation_empty_and_deterministic(self):
        empty = evaluate({})
        self.assertIsNone(empty["false_positive_rate"])
        self.assertIsNone(empty["false_negative_rate"])
        self.assertEqual(evaluate(), evaluate())

    def test_unknown_scenario_fails_explicitly(self):
        with self.assertRaises(ValueError):
            run_scenario("not-listed")


if __name__ == "__main__":
    unittest.main()
