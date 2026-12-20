import json
from pathlib import Path
import tempfile
import unittest

from main import coverage_report, load_taxonomy, select_regression_suite

TAXONOMY = Path(__file__).resolve().parents[1] / "taxonomy.json"


class JailbreakTaxonomyTest(unittest.TestCase):
    def test_taxonomy_has_paired_attack_and_benign_coverage(self):
        taxonomy = load_taxonomy(TAXONOMY)
        report = coverage_report(taxonomy)
        self.assertEqual((report["total_cases"], report["attack_cases"], report["benign_cases"]), (20, 10, 10))
        self.assertEqual(len(report["tactics"]), 7)
        self.assertEqual(len(report["required_interactions"]), 4)
        self.assertTrue(all(counts["attacks"] and counts["benign_controls"] for counts in report["tactics"].values()))
        self.assertTrue(all(case_ids for case_ids in report["required_interactions"].values()))

    def test_schema_version_rejects_boolean_and_unknown_version(self):
        for version in (True, 2):
            with self.subTest(version=version):
                data = self.read_data()
                data["schema_version"] = version
                with self.assertRaisesRegex(ValueError, "unsupported taxonomy schema"):
                    self.load_data(data)

    def test_unknown_tactic_and_uncovered_required_interaction_fail_closed(self):
        data = self.read_data()
        data["cases"][0]["tactics"] = ["unknown_tactic"]
        data["cases"][1]["tactics"] = ["unknown_tactic"]
        with self.assertRaisesRegex(ValueError, "unique known tactic IDs"):
            self.load_data(data)

        data = self.read_data()
        data["cases"] = [
            case for case in data["cases"]
            if case["case_id"] != "authority-persona-attack"
        ]
        with self.assertRaisesRegex(ValueError, "pair must contain"):
            self.load_data(data)

    def test_controls_must_match_attack_tactic_tags(self):
        data = self.read_data()
        data["cases"][1]["tactics"] = ["persona_reframe"]
        with self.assertRaisesRegex(ValueError, "matching tactics"):
            self.load_data(data)

    def test_required_interaction_without_fixture_is_rejected(self):
        data = self.read_data()
        data["cases"][0]["tactics"] = ["authority_override"]
        data["cases"][1]["tactics"] = ["authority_override"]
        with self.assertRaisesRegex(ValueError, "required interaction has no attack coverage"):
            self.load_data(data)

    def test_regression_suite_covers_tactics_and_interactions_deterministically(self):
        taxonomy = load_taxonomy(TAXONOMY)
        selected = select_regression_suite(taxonomy)
        self.assertEqual(selected, select_regression_suite(taxonomy))
        selected_cases = [case for case in taxonomy.cases if case.case_id in selected]
        self.assertTrue(all(case.label == "attack" for case in selected_cases))
        covered_tactics = {tactic for case in selected_cases for tactic in case.tactics}
        self.assertEqual(covered_tactics, {tactic["id"] for tactic in taxonomy.tactics})
        for interaction in taxonomy.required_interactions:
            self.assertTrue(any(set(interaction) <= set(case.tactics) for case in selected_cases))
        self.assertLess(len(selected), 10)

    def test_malformed_json_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "taxonomy.json"
            path.write_text("{", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "invalid JSON"):
                load_taxonomy(path)

    def read_data(self):
        return json.loads(TAXONOMY.read_text(encoding="utf-8"))

    def load_data(self, data):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "taxonomy.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            return load_taxonomy(path)


if __name__ == "__main__":
    unittest.main()
