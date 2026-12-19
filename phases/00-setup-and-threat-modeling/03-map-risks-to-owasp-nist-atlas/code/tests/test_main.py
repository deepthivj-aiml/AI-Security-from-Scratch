import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import (SUPPORT_AGENT_FEATURES, SUPPORT_AGENT_FINDINGS, Finding, applicable,  # noqa: E402
                  coverage, crosswalk, load_catalog, main, validate_catalog)


def status(rows, cid):
    return next(r["status"] for r in rows if r["id"] == cid)


class MappingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_catalog()

    def test_catalog_has_all_ten_owasp_2025_categories(self):
        self.assertEqual(list(self.catalog["owasp"]), [f"LLM{n:02d}" for n in range(1, 11)])
        self.assertEqual(self.catalog["owasp"]["LLM06"]["name"], "Excessive Agency")

    def test_mapping_to_undefined_id_is_rejected(self):
        broken = copy.deepcopy(self.catalog)
        broken["riskMap"]["jailbreak"]["atlas"] = ["AML.T9999"]
        with self.assertRaisesRegex(ValueError, "AML.T9999"):
            validate_catalog(broken)

    def test_applicability_follows_features(self):
        chat_only = set(applicable(self.catalog, set()))
        self.assertNotIn("LLM06", chat_only)
        self.assertNotIn("LLM08", chat_only)
        self.assertIn("LLM01", chat_only)
        self.assertIn("LLM06", applicable(self.catalog, {"tools"}))

    def test_status_ladder_for_support_agent(self):
        rows = coverage(self.catalog, SUPPORT_AGENT_FEATURES, SUPPORT_AGENT_FINDINGS)
        self.assertEqual(status(rows, "LLM01"), "verified")
        self.assertEqual(status(rows, "LLM07"), "untested")
        self.assertEqual(status(rows, "LLM02"), "open")
        self.assertEqual(status(rows, "LLM05"), "gap")
        self.assertEqual(status(rows, "LLM03"), "gap")

    def test_not_applicable_unless_a_finding_proves_otherwise(self):
        rows = coverage(self.catalog, set(), [])
        self.assertEqual(status(rows, "LLM08"), "n/a")
        rows = coverage(self.catalog, set(), [Finding("X", "t", "vector-tenant-leak", "c", "t")])
        self.assertEqual(status(rows, "LLM08"), "verified")

    def test_one_finding_can_cover_two_owasp_categories(self):
        rows = coverage(self.catalog, {"rag"}, [Finding("R", "t", "rag-poisoning")])
        self.assertEqual(status(rows, "LLM04"), "open")
        self.assertEqual(status(rows, "LLM08"), "open")

    def test_unknown_risk_tag_fails(self):
        with self.assertRaises(ValueError):
            coverage(self.catalog, set(), [Finding("X", "t", "made-up")])

    def test_crosswalk_includes_atlas_names(self):
        row = crosswalk(self.catalog, [SUPPORT_AGENT_FINDINGS[0]])[0]
        self.assertEqual(row["atlas"], ["AML.T0051.001 LLM Prompt Injection: Indirect"])

    def test_fail_on_gap_gates_the_run(self):
        self.assertEqual(main(["--fail-on", "gap"]), 1)
        self.assertEqual(main(["--fail-on", ""]), 0)


if __name__ == "__main__":
    unittest.main()
