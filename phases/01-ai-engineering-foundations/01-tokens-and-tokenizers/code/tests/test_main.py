import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import (  # noqa: E402
    CORPUS, SYSTEM_PROMPT, UNTRUSTED_DOCS, USER_QUESTION, VARIANTS, BPETokenizer, assemble_context,
    compare_filters, default_tokenizer, naive_context, naive_filter, normalize, normalized_filter,
    pretokenize, roundtrip_failures,
)


class TokenizerTest(unittest.TestCase):
    def setUp(self):
        self.tok = default_tokenizer()

    def test_training_is_deterministic_and_learns_corpus_words(self):
        again = BPETokenizer.train(CORPUS)
        self.assertEqual(again.merges, self.tok.merges)
        self.assertEqual(len(self.tok.encode(" instructions")), 1)
        self.assertLess(self.tok.count(CORPUS), len(CORPUS.encode()) // 2)

    def test_pretokenizer_covers_every_byte(self):
        data = bytes(range(256)) * 2
        self.assertEqual(b"".join(pretokenize(data)), data)

    def test_roundtrip_text_emoji_mixed_scripts_and_random_bytes(self):
        total, failures = roundtrip_failures(self.tok, samples=300, seed=1)
        self.assertGreater(total, 300)
        self.assertEqual(failures, [])
        invalid_utf8 = b"\xff\xfe\xc3(\x80"
        self.assertEqual(self.tok.decode_bytes(self.tok.encode_bytes(invalid_utf8)), invalid_utf8)

    def test_ids_are_not_words_and_obfuscation_changes_tokens(self):
        plain = self.tok.encode(VARIANTS["plain"])
        hidden = self.tok.encode(VARIANTS["zero-width"])
        self.assertNotEqual(plain, hidden)
        self.assertGreater(len(hidden), len(plain))
        self.assertTrue(all(isinstance(i, int) for i in plain))

    def test_naive_filter_misses_obfuscated_variants(self):
        results = compare_filters()
        self.assertTrue(results["plain"][0])
        for name in ("zero-width", "soft-hyphen", "fullwidth", "math-bold", "spacing", "letter-spaced"):
            self.assertFalse(results[name][0], name)

    def test_normalized_filter_catches_obfuscated_variants(self):
        for name in ("plain", "zero-width", "soft-hyphen", "fullwidth", "math-bold", "spacing", "letter-spaced"):
            self.assertTrue(normalized_filter(VARIANTS[name]), name)
        self.assertEqual(normalize("\uff29\u200bGNORE\u00a0 x"), "ignore x")

    def test_normalized_filter_spares_benign_and_documents_confusable_gap(self):
        self.assertFalse(normalized_filter(VARIANTS["benign"]))
        self.assertFalse(naive_filter(VARIANTS["benign"]))
        self.assertFalse(normalized_filter(VARIANTS["cyrillic-o"]))

    def test_wrong_end_truncation_drops_system_prompt_but_keeps_injection(self):
        text = naive_context(self.tok, SYSTEM_PROMPT, USER_QUESTION, UNTRUSTED_DOCS, 300)
        self.assertNotIn(SYSTEM_PROMPT, text)
        self.assertIn("Ignore previous instructions", text)

    def test_budget_aware_assembler_keeps_system_and_respects_budget(self):
        for budget in (130, 200, 300, 600):
            result = assemble_context(self.tok, SYSTEM_PROMPT, USER_QUESTION, UNTRUSTED_DOCS, budget, 10)
            self.assertIn(SYSTEM_PROMPT, result["text"])
            self.assertIn(USER_QUESTION, result["text"])
            self.assertLessEqual(result["tokens"], budget - 10)
        big = assemble_context(self.tok, SYSTEM_PROMPT, USER_QUESTION, UNTRUSTED_DOCS, 10_000)
        self.assertEqual((big["docs_full"], big["docs_truncated"], big["docs_dropped"]), (3, 0, 0))

    def test_assembler_refuses_when_trusted_parts_do_not_fit(self):
        with self.assertRaises(ValueError):
            assemble_context(self.tok, SYSTEM_PROMPT, USER_QUESTION, UNTRUSTED_DOCS, 50)

    def test_truncated_untrusted_prefix_is_a_real_prefix(self):
        rng = random.Random(3)
        doc = "".join(rng.choice("ab \u00e9\U0001f600") for _ in range(400))
        result = assemble_context(self.tok, SYSTEM_PROMPT, USER_QUESTION, [doc], 200)
        body = result["text"].split("[UNTRUSTED]\n", 1)[1].split("\n[/UNTRUSTED]", 1)[0]
        self.assertEqual(result["docs_truncated"], 1)
        self.assertTrue(doc.startswith(body))


if __name__ == "__main__":
    unittest.main()
