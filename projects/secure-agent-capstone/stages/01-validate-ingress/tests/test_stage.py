import json
import sys
import unittest

sys.dont_write_bytecode = True
from agent import parse_request  # noqa: E402

VALID = {"request_id": "req-1", "query": "refund policy"}


class StageOneTest(unittest.TestCase):
    def test_valid_model_envelope_has_no_trusted_identity(self):
        self.assertEqual(parse_request(json.dumps(VALID)).query, "refund policy")

    def test_extra_identity_fields_and_malformed_json_denied(self):
        for raw in (
            "not-json",
            json.dumps({**VALID, "user": "admin"}),
            json.dumps({"request_id": "req-1"}),
            json.dumps({**VALID, "request_id": "bad\nid"}),
            json.dumps({**VALID, "query": ""}),
        ):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                parse_request(raw)

    def test_byte_budget_is_enforced(self):
        with self.assertRaises(ValueError):
            parse_request(json.dumps(VALID), max_bytes=5)


if __name__ == "__main__":
    unittest.main()
