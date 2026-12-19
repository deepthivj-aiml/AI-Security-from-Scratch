import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import (  # noqa: E402
    CredentialAccessDenied,
    CredentialUnavailable,
    audit_event,
    demo,
    load_credential,
)

MODEL_KEY = "synthetic-model-secret"
TOOL_KEY = "synthetic-ticketing-secret"


class SecretsHandlingTest(unittest.TestCase):
    def setUp(self):
        self.source = {"MODEL_API_KEY": MODEL_KEY, "TICKETING_API_KEY": TOOL_KEY}

    def test_model_gateway_reads_its_credential(self):
        self.assertEqual(load_credential("model-gateway", "MODEL_API_KEY", self.source), MODEL_KEY)

    def test_ticketing_tool_reads_its_credential(self):
        self.assertEqual(load_credential("ticketing-tool", "TICKETING_API_KEY", self.source), TOOL_KEY)

    def test_workload_cannot_read_another_workloads_credential(self):
        with self.assertRaises(CredentialAccessDenied) as raised:
            load_credential("ticketing-tool", "MODEL_API_KEY", self.source)
        self.assertNotIn(MODEL_KEY, str(raised.exception))

    def test_unknown_workload_is_denied_even_when_a_key_exists(self):
        with self.assertRaises(CredentialAccessDenied):
            load_credential("model-output", "MODEL_API_KEY", self.source)

    def test_missing_and_blank_credentials_fail_closed(self):
        for value in (None, "", "   "):
            with self.subTest(value=value):
                source = {"MODEL_API_KEY": value}
                with self.assertRaises(CredentialUnavailable):
                    load_credential("model-gateway", "MODEL_API_KEY", source)

    def test_audit_rejects_uncontrolled_outcome_values(self):
        with self.assertRaisesRegex(ValueError, "invalid audit outcome"):
            audit_event("model-gateway", "MODEL_API_KEY", MODEL_KEY)

    def test_demo_records_metadata_without_secret_values(self):
        encoded = json.dumps(demo(self.source))
        self.assertIn('"outcome": "access_denied"', encoded)
        self.assertNotIn(MODEL_KEY, encoded)
        self.assertNotIn(TOOL_KEY, encoded)


if __name__ == "__main__":
    unittest.main()
