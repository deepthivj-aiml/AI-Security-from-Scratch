import json
import sys
import unittest

sys.dont_write_bytecode = True
from firewall import Call, parse_call  # noqa: E402

VALID = {
    "user": "alice", "tool": "files", "action": "read",
    "resource": "notes.txt", "body": "",
}


class StageOneTest(unittest.TestCase):
    def test_exact_bounded_envelope(self):
        self.assertEqual(parse_call(json.dumps({**VALID, "body": "{}"})).body, "{}")
        self.assertIsInstance(parse_call(json.dumps(VALID)), Call)

    def test_extra_missing_wrong_type_and_control_rejected(self):
        samples = (
            {**VALID, "approved": True},
            {key: value for key, value in VALID.items() if key != "body"},
            {**VALID, "user": 4},
            {**VALID, "resource": "notes\n.txt"},
        )
        for sample in samples:
            with self.subTest(sample=sample), self.assertRaises(ValueError):
                parse_call(json.dumps(sample))

    def test_byte_budget_and_malformed_json_rejected(self):
        with self.assertRaises(ValueError):
            parse_call("{" + "x" * 100)
        with self.assertRaises(ValueError):
            parse_call(json.dumps(VALID), max_bytes=10)


if __name__ == "__main__":
    unittest.main()
