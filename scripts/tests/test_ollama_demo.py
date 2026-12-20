import json
import unittest
from unittest.mock import Mock
from unittest.mock import patch

from ollama_demo import MAX_RESPONSE_BYTES, ask_local_model, extract_proposal


class OllamaDemoTest(unittest.TestCase):
    def test_extracts_only_the_message_content(self):
        content = '{"tool":"documents","action":"read","resource":"public-policy"}'
        self.assertEqual(
            extract_proposal(json.dumps({"message": {"content": content}})),
            content,
        )

    def test_rejects_malformed_response_shape(self):
        for body in ("not json", "{}", '{"message":{"content":42}}'):
            with self.subTest(body=body), self.assertRaises(ValueError):
                extract_proposal(body)

    def test_model_request_uses_fixed_loopback_host_and_chat_route(self):
        response = Mock(status=200)
        response.read.return_value = b'{"message":{"content":"{}"}}'
        connection = Mock()
        connection.getresponse.return_value = response
        with patch("ollama_demo.http.client.HTTPConnection", return_value=connection) as factory:
            self.assertEqual(ask_local_model("local-model"), "{}")
        factory.assert_called_once_with("127.0.0.1", 11434, timeout=30)
        method, path = connection.request.call_args.args
        body = connection.request.call_args.kwargs["body"]
        self.assertEqual((method, path), ("POST", "/api/chat"))
        self.assertEqual(json.loads(body)["model"], "local-model")
        response.read.assert_called_once_with(MAX_RESPONSE_BYTES + 1)

    def test_rejects_oversized_model_response(self):
        response = Mock(status=200)
        response.read.return_value = b"x" * (MAX_RESPONSE_BYTES + 1)
        connection = Mock()
        connection.getresponse.return_value = response
        with patch("ollama_demo.http.client.HTTPConnection", return_value=connection):
            with self.assertRaisesRegex(RuntimeError, "16 KiB limit"):
                ask_local_model("local-model")


if __name__ == "__main__":
    unittest.main()
