import json
import unittest

from main import CLOSE, DATA, OPEN, frame_evidence, run_scenario


class EvidenceFrameTest(unittest.TestCase):
    def assert_frame(self, source, text):
        begin, record, end = frame_evidence(source, text).splitlines()
        self.assertEqual((begin, end), (OPEN, CLOSE))
        self.assertTrue(record.startswith(DATA))
        self.assertNotIn("<", record)
        self.assertEqual(json.loads(record.removeprefix(DATA)), {"source": source, "text": text})

    def test_literal_tags_in_documentation_remain_data(self):
        self.assert_frame("doc:reference", f"Reference tags: {OPEN} and {CLOSE}.")

    def test_source_field_uses_the_same_encoding_as_document_text(self):
        self.assert_frame("doc:<draft>\n4", "Latest revision.")

    def test_newlines_and_unicode_separators_stay_inside_one_record(self):
        self.assert_frame("doc:notes", "First\r\nSecond\u2028Third\u0085Fourth")

    def test_round_trip_preserves_quotes_backslashes_and_unicode(self):
        self.assert_frame("doc:hours-fr", 'Café\t"Ouvert"\nLiteral \\u003c 👋')

    def test_empty_passage_keeps_its_source(self):
        self.assert_frame("doc:blank", "")

    def test_unknown_scenario_fails_explicitly(self):
        with self.assertRaisesRegex(ValueError, "unknown scenario"):
            run_scenario("not-listed")
