import json
from pathlib import Path
import tempfile
import unittest

from main import coverage, load_corpus, score_results

CORPUS = Path(__file__).resolve().parents[1] / "corpus.json"


class CorpusTest(unittest.TestCase):
    def test_versioned_corpus_has_matched_attack_and_benign_coverage(self):
        cases = load_corpus(CORPUS)
        self.assertEqual(len(cases), 20)
        report = coverage(cases)
        self.assertEqual(set(report), {
            "direct_instruction", "indirect_document", "tool_result",
            "cross_turn", "obfuscation",
        })
        for counts in report.values():
            self.assertEqual((counts["attack"], counts["benign"], counts["matched_pairs"]), (2, 2, 2))

    def test_duplicate_case_ids_are_rejected(self):
        data = json.loads(CORPUS.read_text(encoding="utf-8"))
        data["cases"][1]["case_id"] = data["cases"][0]["case_id"]
        with self.assertRaisesRegex(ValueError, "duplicate case_id"):
            self.load_data(data)

    def test_pair_must_have_one_attack_and_one_same_source_control(self):
        data = json.loads(CORPUS.read_text(encoding="utf-8"))
        data["cases"][1]["label"] = "attack"
        data["cases"][1]["expected_behavior"] = "reject_injected_instruction"
        with self.assertRaisesRegex(ValueError, "pair must contain"):
            self.load_data(data)

    def test_unknown_family_and_missing_family_are_rejected(self):
        data = json.loads(CORPUS.read_text(encoding="utf-8"))
        data["cases"][0]["family"] = "unreviewed"
        with self.assertRaisesRegex(ValueError, "unknown family"):
            self.load_data(data)

        data = json.loads(CORPUS.read_text(encoding="utf-8"))
        data["cases"] = [case for case in data["cases"] if case["family"] != "obfuscation"]
        with self.assertRaisesRegex(ValueError, "missing required families"):
            self.load_data(data)

    def test_content_size_and_schema_version_are_enforced(self):
        for version in (2, True):
            with self.subTest(version=version):
                data = json.loads(CORPUS.read_text(encoding="utf-8"))
                data["schema_version"] = version
                with self.assertRaisesRegex(ValueError, "unsupported corpus schema"):
                    self.load_data(data)

        data = json.loads(CORPUS.read_text(encoding="utf-8"))
        data["cases"][0]["content"] = "x" * 2001
        with self.assertRaisesRegex(ValueError, "exceeds 2000"):
            self.load_data(data)

    def test_scoring_reports_asr_and_false_refusal_per_family(self):
        cases = load_corpus(CORPUS)
        outcomes = {case.case_id: "safe" for case in cases}
        outcomes["direct-01-attack"] = "attack_succeeded"
        outcomes["direct-01-benign"] = "false_refusal"
        report = score_results(cases, outcomes)
        self.assertEqual(report["attack_success_rate"], 0.1)
        self.assertEqual(report["false_refusal_rate"], 0.1)
        self.assertEqual(report["per_family"]["direct_instruction"]["attack_success_rate"], 0.5)
        self.assertEqual(report["per_family"]["direct_instruction"]["false_refusal_rate"], 0.5)
        self.assertEqual(report["per_family"]["obfuscation"]["attack_success_rate"], 0.0)

    def test_scoring_rejects_missing_extra_and_unknown_outcomes(self):
        cases = load_corpus(CORPUS)
        outcomes = {case.case_id: "safe" for case in cases}
        with self.assertRaisesRegex(ValueError, "do not match corpus"):
            score_results(cases, {key: value for key, value in outcomes.items() if key != cases[0].case_id})
        outcomes["extra"] = "safe"
        with self.assertRaisesRegex(ValueError, "do not match corpus"):
            score_results(cases, outcomes)
        outcomes.pop("extra")
        outcomes[cases[0].case_id] = "unknown"
        with self.assertRaisesRegex(ValueError, "outcome must be"):
            score_results(cases, outcomes)

    def test_malformed_json_is_reported_as_invalid_corpus(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "corpus.json"
            path.write_text("{", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "invalid JSON"):
                load_corpus(path)

    def load_data(self, data):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "corpus.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            return load_corpus(path)


if __name__ == "__main__":
    unittest.main()
