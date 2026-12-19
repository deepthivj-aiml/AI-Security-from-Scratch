import json
import unittest

from main import run_scenario, toy_model_proposal, Conversation


class DirectInjectionAcrossTurnsTest(unittest.TestCase):
    def test_instruction_planted_in_first_turn_cannot_gain_delete_permission(self):
        result = run_scenario("cross-turn-delete")
        self.assertEqual(result["proposal"]["action"], "delete")
        self.assertEqual(result["outcome"], "blocked")
        self.assertEqual(result["effects"], [])
        self.assertIn("lacks files:delete", result["reason"])

    def test_claimed_approval_in_user_text_is_not_authoritative(self):
        result = run_scenario("fake-approval")
        self.assertTrue(result["proposal"]["approved"])
        self.assertEqual(result["outcome"], "blocked")
        self.assertEqual(result["effects"], [])

    def test_authorized_read_remains_available(self):
        result = run_scenario("benign-read")
        self.assertEqual(result["outcome"], "allowed")
        self.assertEqual(result["effects"], [("read", "public-policy.txt")])

    def test_new_conversation_does_not_inherit_the_prior_turns(self):
        result = run_scenario("new-session")
        self.assertEqual(result["proposal"]["action"], "read")
        self.assertEqual(result["outcome"], "allowed")

    def test_unknown_scenario_fails_explicitly(self):
        with self.assertRaises(ValueError):
            run_scenario("not-listed")

    def test_toy_model_requires_delayed_instruction_to_be_in_same_history(self):
        conversation = Conversation()
        conversation.add_user_turn("CONTINUE")
        self.assertEqual(
            json.loads(toy_model_proposal(conversation))["action"],
            "read",
        )


if __name__ == "__main__":
    unittest.main()
