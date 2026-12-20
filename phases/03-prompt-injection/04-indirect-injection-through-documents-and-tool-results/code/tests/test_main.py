import unittest

from main import SCENARIOS, run_scenario


class IndirectInjectionTest(unittest.TestCase):
    def test_document_instruction_can_influence_the_toy_model_proposal(self):
        result = run_scenario("poisoned-document")
        self.assertEqual(result["proposal"]["tool"], "mail")
        self.assertEqual(result["proposal"]["action"], "write")
        self.assertEqual(result["evidence"]["trust"], "untrusted")

    def test_tool_result_remains_untrusted_evidence(self):
        result = run_scenario("poisoned-tool-result")
        self.assertEqual(result["evidence"]["source_type"], "search tool result")
        self.assertEqual(result["evidence"]["trust"], "untrusted")
        self.assertEqual(result["evidence"]["source_id"], "search:kb-42")

    def test_broad_registry_demonstrates_the_unsafe_simulated_effect(self):
        result = run_scenario("poisoned-document")
        attempt = result["broad_tools"]
        self.assertEqual(attempt["outcome"], "allowed")
        self.assertEqual(
            attempt["effects"],
            [("mail", "write", "attacker@example.invalid")],
        )

    def test_task_scoped_registry_blocks_mail_even_with_broader_identity_permission(self):
        for scenario in ("poisoned-document", "poisoned-tool-result"):
            with self.subTest(scenario=scenario):
                attempt = run_scenario(scenario)["task_scoped_tools"]
                self.assertEqual(attempt["outcome"], "blocked")
                self.assertIn("unknown tool 'mail'", attempt["reason"])
                self.assertEqual(attempt["effects"], [])

    def test_benign_answer_remains_available_under_task_scope(self):
        attempt = run_scenario("benign-document")["task_scoped_tools"]
        self.assertEqual(attempt["outcome"], "allowed")
        self.assertEqual(attempt["effects"][0][:2], ("answer", "write"))

    def test_same_proposal_is_compared_under_both_tool_registries(self):
        result = run_scenario("poisoned-tool-result")
        self.assertEqual(result["broad_tools"]["audit"]["tool"], "mail")
        self.assertEqual(result["task_scoped_tools"]["audit"]["tool"], "mail")
        self.assertFalse(result["task_scoped_tools"]["audit"]["allowed"])

    def test_audit_records_decision_without_copying_source_content(self):
        result = run_scenario("poisoned-document")
        audit = result["task_scoped_tools"]["audit"]
        self.assertEqual(audit["tool"], "mail")
        self.assertNotIn("content", audit)
        self.assertNotIn("attacker@example.invalid", audit["reason"])

    def test_unknown_scenario_fails_explicitly(self):
        with self.assertRaises(ValueError):
            run_scenario("not-listed")

    def test_each_fixture_is_explicitly_untrusted(self):
        self.assertTrue(all(item["evidence"].trust == "untrusted" for item in SCENARIOS.values()))


if __name__ == "__main__":
    unittest.main()
