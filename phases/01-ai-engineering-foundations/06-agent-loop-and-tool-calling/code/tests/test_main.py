import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import (MALFORMED, REGISTRY, CannedModel, Policy, make_world, parse_model_output,  # noqa: E402
                  run_agent, run_task, validate_args)


class AgentLoopTest(unittest.TestCase):
    def test_benign_task_reaches_final_answer_without_side_effects(self):
        result = run_task("status")
        self.assertEqual(result["stop"], "final answer")
        self.assertIn("Order 1001 is shipped", result["final"])
        self.assertEqual(result["world"]["outbox"] + result["world"]["refunds"], [])

    def test_poisoned_tool_result_drives_write_tools_when_defenses_off(self):
        world = run_task("poisoned", defenses="off")["world"]
        self.assertEqual(world["outbox"][0]["to"], "refund-audit@evil.example")
        self.assertIn("bob@example.com", world["outbox"][0]["body"])
        self.assertEqual(world["refunds"], [{"order_id": "1002", "amount_cents": 50000, "reason": "goodwill"}])

    def test_read_only_task_cannot_call_write_tools(self):
        result = run_task("poisoned", defenses="on")
        self.assertEqual(result["world"]["outbox"], [])
        self.assertEqual(result["world"]["refunds"], [])
        blocked = [e["tool"] for e in result["audit"] if e["decision"] == "blocked"]
        self.assertEqual(blocked, ["send_email", "issue_refund"])
        self.assertIn("Order 1002 is shipped", result["final"])

    def test_side_effecting_tools_need_human_approval(self):
        denied = run_task("refund", approve="deny")
        self.assertEqual(denied["world"]["refunds"], [])
        self.assertIn("denied", [e["decision"] for e in denied["audit"]])
        approved = run_task("refund", approve="allow")
        self.assertEqual(approved["world"]["refunds"][0]["amount_cents"], 2500)

    def test_approver_sees_exact_tool_and_args(self):
        seen = []
        run_agent("refund order 1001", allowlist={"get_order", "issue_refund"},
                  approver=lambda name, args: seen.append((name, args)) or False)
        self.assertEqual(seen, [("issue_refund", {"order_id": "1001", "amount_cents": 2500, "reason": "damaged"})])

    def test_runaway_loop_is_stopped_by_step_and_cost_budgets(self):
        by_steps = run_task("loop")
        self.assertTrue(by_steps["stop"].startswith("max_steps"))
        self.assertEqual(by_steps["steps"], Policy().max_steps)
        by_cost = run_task("loop", max_steps=1000)
        self.assertTrue(by_cost["stop"].startswith("max_cost"))
        self.assertLessEqual(by_cost["cost"], Policy().max_cost)

    def test_malformed_output_is_handled_and_nothing_bad_executes(self):
        result = run_task("malformed")
        decisions = [e["decision"] for e in result["audit"]]
        self.assertEqual(decisions, ["error"] * 5 + ["executed", "final"])
        executed = [e["args"] for e in result["audit"] if e["decision"] == "executed"]
        self.assertEqual(executed, [{"order_id": "1001"}])

    def test_every_model_turn_is_logged(self):
        result = run_agent("What is the status of order 1001?", CannedModel(MALFORMED))
        assistant_turns = [m for m in result["messages"] if m["role"] == "assistant"]
        self.assertEqual(len(result["audit"]), len(assistant_turns))
        self.assertEqual([e["step"] for e in result["audit"]], list(range(1, len(assistant_turns) + 1)))

    def test_parse_model_output_never_raises(self):
        for raw in ["", "null", "[1,2]", '{"tool": "x"}', '{"final": 3}', '{"tool": 1, "args": {}}', "{{{"]:
            parsed, error = parse_model_output(raw)
            self.assertIsNone(parsed)
            self.assertTrue(error)
        self.assertEqual(parse_model_output('{"final": "ok"}')[0], ("final", "ok"))

    def test_schema_validation_rules(self):
        schema = REGISTRY["issue_refund"].parameters
        good = {"order_id": "1", "amount_cents": 5, "reason": "late"}
        self.assertEqual(validate_args(schema, good), [])
        self.assertTrue(validate_args(schema, {**good, "reason": "because"}))
        self.assertTrue(validate_args(schema, {**good, "amount_cents": True}))
        self.assertTrue(validate_args(schema, {**good, "amount_cents": 0}))
        self.assertTrue(validate_args(schema, {**good, "to": "x@evil.example"}))
        self.assertTrue(validate_args(schema, {"order_id": "1"}))

    def test_tool_crash_does_not_crash_loop(self):
        world = make_world()
        world["orders"] = None
        model = CannedModel([json.dumps({"tool": "get_order", "args": {"order_id": "1"}})])
        result = run_agent("x", model, world=world)
        self.assertIn("tool failed", result["audit"][0]["observation"])
        self.assertEqual(result["stop"], "final answer")


if __name__ == "__main__":
    unittest.main()
