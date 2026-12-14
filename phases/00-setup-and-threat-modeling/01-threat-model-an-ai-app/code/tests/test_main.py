import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import SUPPORT_AGENT, Component, Flow, boundary_crossings, threat_model  # noqa: E402


class ThreatModelTest(unittest.TestCase):
    def test_same_trust_flow_is_not_a_boundary(self):
        comps = [Component("a", "api", "trusted"), Component("b", "datastore", "trusted")]
        self.assertEqual(list(boundary_crossings(comps, [Flow("a", "b", "x")])), [])

    def test_untrusted_ticket_into_llm_flags_injection_and_spoofing(self):
        cats = {(c, f.src, f.dst) for c, f, _ in threat_model(*SUPPORT_AGENT)}
        self.assertIn(("Tampering", "ticket", "llm"), cats)
        self.assertIn(("Spoofing", "ticket", "llm"), cats)

    def test_llm_to_tool_flags_privilege_escalation(self):
        cats = {(c, f.dst) for c, f, _ in threat_model(*SUPPORT_AGENT)}
        self.assertIn(("Elevation of privilege", "refund_api"), cats)

    def test_trusted_system_prompt_is_not_an_injection_source(self):
        cats = {(c, f.src) for c, f, _ in threat_model(*SUPPORT_AGENT)}
        self.assertNotIn(("Tampering", "app"), cats)

    def test_unknown_component_rejected(self):
        with self.assertRaises(ValueError):
            list(boundary_crossings([], [Flow("x", "y", "z")]))


if __name__ == "__main__":
    unittest.main()
