import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import command_argv, html_text, parameterized_search, parse_structured, url_segment  # noqa: E402


ATTACK = '"><img src=x onerror=alert(1)>'


class OutputEncodingTest(unittest.TestCase):
    def test_html_text_cannot_break_out_of_attribute_or_element(self):
        value = html_text(ATTACK)
        self.assertNotIn("<img", value)
        self.assertIn("&lt;img", value)
        self.assertIn("&quot;", value)

    def test_url_segment_is_one_encoded_segment(self):
        self.assertNotIn("/", url_segment("../admin?x=1&y=2"))
        self.assertEqual(url_segment("a b"), "a%20b")

    def test_sql_input_stays_in_bound_parameter(self):
        query, values = parameterized_search("alice' OR 1=1 --")
        self.assertNotIn("alice", query)
        self.assertEqual(values, ("alice' OR 1=1 --",))

    def test_command_uses_argv_without_shell_metacharacter_parsing(self):
        invocation = command_argv("git", "status", "; rm -rf .")
        self.assertEqual(invocation.argv, ("git", "status", "; rm -rf ."))

    def test_command_allowlist_and_nul_rejected(self):
        with self.assertRaisesRegex(ValueError, "allowlisted"):
            command_argv("sh", "-c", "id")
        with self.assertRaisesRegex(ValueError, "NUL"):
            command_argv("git", "x\0y")

    def test_structured_output_has_exact_fields_and_types(self):
        self.assertEqual(
            parse_structured('{"subject":"hello","recipient":"ops"}'),
            {"subject": "hello", "recipient": "ops"},
        )
        for bad in ("[]", "{}", '{"recipient":"ops","subject":"x","cc":"a"}',
                    '{"recipient":7,"subject":"x"}', "not-json"):
            with self.assertRaises(ValueError):
                parse_structured(bad)


if __name__ == "__main__":
    unittest.main()
