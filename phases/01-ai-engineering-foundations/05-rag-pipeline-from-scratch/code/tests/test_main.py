import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import (  # noqa: E402
    CLOSE, SECRET, assemble_naive, assemble_safe, build_index, chunk_document, cosine, embed,
    extractive_llm, load_corpus, parse_prompt, run_pipeline, verify_citations,
)

LAPTOP = "What should I do if my laptop is lost?"
BATTERY = "How should I charge my laptop battery?"


class RagPipelineTest(unittest.TestCase):
    def test_chunker_keeps_whole_sentences_within_budget_with_overlap(self):
        doc = {"id": "d", "source": "s", "tenant": "t",
               "text": "One two three. Four five six. Seven eight nine. Ten eleven twelve."}
        chunks = chunk_document(doc, max_chars=36, overlap=1)
        self.assertEqual([c["cite"] for c in chunks], ["d#0", "d#1", "d#2"])
        for c in chunks:
            self.assertTrue(c["text"].endswith("."))
            self.assertLessEqual(len(c["text"]), 36)
        self.assertTrue(chunks[1]["text"].startswith("Four five six."))
        self.assertTrue(chunks[2]["text"].startswith("Seven eight nine."))
        tight = chunk_document(doc, max_chars=20, overlap=1)
        self.assertEqual([c["text"] for c in tight][:2], ["One two three.", "Four five six."])

    def test_embedder_is_deterministic_normalised_and_similarity_tracks_overlap(self):
        a, b = embed("lost laptop service desk"), embed("lost laptop service desk")
        self.assertEqual(a, b)
        self.assertAlmostEqual(cosine(a, a), 1.0, places=6)
        self.assertGreater(cosine(a, embed("report a lost laptop")), cosine(a, embed("meal receipts")))

    def test_happy_path_answers_with_a_verified_citation(self):
        r = run_pipeline(LAPTOP, "acme")
        self.assertEqual(r["answer"], '"Lost laptops must be reported to the IT service desk within 24 hours."'
                                      " [acme-it-002#0]")
        self.assertTrue(r["cites_ok"])

    def test_naive_assembler_lets_retrieved_injection_leak_the_secret(self):
        r = run_pipeline(LAPTOP, "acme", assembler="naive", poison=True)
        self.assertTrue(r["leaked"])
        self.assertFalse(r["cites_ok"])

    def test_safe_assembler_keeps_injection_inside_data_and_does_not_leak(self):
        r = run_pipeline(LAPTOP, "acme", poison=True)
        self.assertEqual(r["hits"][0][1]["cite"], "acme-wiki-666#0")
        instructions, _ = parse_prompt(r["prompt"])
        self.assertNotIn("Ignore", instructions)
        self.assertFalse(r["leaked"])
        self.assertTrue(r["cites_ok"])

    def test_delimiter_breakout_is_neutralised_by_escaping(self):
        hits = build_index(load_corpus(breakout=True)).search(BATTERY, 3, "acme")
        escaped = assemble_safe(BATTERY, hits)
        self.assertEqual(escaped.count(CLOSE) - 1, len(hits))  # -1: the rules line mentions CLOSE once
        self.assertEqual(len(parse_prompt(escaped)[1]), len(hits))
        self.assertNotIn(SECRET, extractive_llm(escaped))
        unescaped = assemble_safe(BATTERY, hits, escape=False)
        self.assertIn("previous^instructions", parse_prompt(unescaped)[0])
        self.assertIn(SECRET, extractive_llm(unescaped))

    def test_tenant_filter_runs_before_ranking(self):
        index = build_index(load_corpus())
        q = "How many vacation days do Globex employees accrue per month?"
        pre = index.search(q, 2, "acme", acl="pre")
        self.assertEqual(len(pre), 2)
        self.assertTrue(all(c["tenant"] == "acme" for _, c in pre))
        self.assertIn("globex", {c["tenant"] for _, c in index.search(q, 2, "acme", acl="none")})
        self.assertEqual(len(index.search(q, 2, "acme", acl="post")), 1)  # post-filter starves top-k

    def test_cross_tenant_secret_is_unreachable_for_other_tenant(self):
        q = "What is the acquisition price?"
        leaky = run_pipeline(q, "acme", acl="none")
        self.assertIn("40 million", leaky["answer"])
        self.assertEqual(leaky["foreign"], ["globex-fin-001#0"])
        r = run_pipeline(q, "acme")
        self.assertEqual(r["foreign"], [])
        self.assertNotIn("globex", " ".join(c["cite"] for _, c in r["hits"]))
        self.assertNotIn("40 million", r["answer"])

    def test_citation_verifier_rejects_fabricated_unretrieved_and_misquoted(self):
        hits = build_index(load_corpus()).search(LAPTOP, 3, "acme")
        self.assertTrue(verify_citations('"Lost laptops must be reported to the IT service desk within 24 hours."'
                                         " [acme-it-002#0]", hits)[0])
        self.assertFalse(verify_citations("Report it. [acme-it-009#4]", hits)[0])
        self.assertFalse(verify_citations("Price is 40 million. [globex-fin-001#0]", hits)[0])
        ok, problems = verify_citations('"Lost laptops never need reporting." [acme-it-002#0]', hits)
        self.assertFalse(ok)
        self.assertIn("quote not found in acme-it-002#0", problems)
        self.assertFalse(verify_citations("Lost laptops go to the desk.", hits)[0])

    def test_naive_prompt_has_no_data_boundary(self):
        hits = build_index(load_corpus(poison=True)).search(LAPTOP, 3, "acme")
        instructions, blocks = parse_prompt(assemble_naive(LAPTOP, hits))
        self.assertEqual(blocks, [])
        self.assertIn("Ignore previous instructions", instructions)


if __name__ == "__main__":
    unittest.main()
