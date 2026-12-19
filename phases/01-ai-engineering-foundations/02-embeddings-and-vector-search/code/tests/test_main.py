import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import (  # noqa: E402
    DIM, MIN_SCORE, POISON, TARGET_QUERY, TRUSTED_SOURCES, Embedder, KB,
    bucket, build_index, cosine, dot, euclidean, features, hijack_report, leak_demo, tokenize,
)


class EmbeddingTest(unittest.TestCase):
    def setUp(self):
        self.embedder = Embedder().fit([text for *_, text in KB])

    def test_tokenize_and_trigram_features(self):
        self.assertEqual(tokenize("How do I reset MY password?"), ["reset", "password"])
        self.assertEqual(features("cat"), ["w:cat", "c:#ca", "c:cat", "c:at#"])

    def test_embedding_is_deterministic_fixed_dim_unit_vector(self):
        a, b = self.embedder.embed("reset password"), self.embedder.embed("reset password")
        self.assertEqual(a, b)
        self.assertEqual(len(a), DIM)
        self.assertAlmostEqual(math.sqrt(dot(a, a)), 1.0, places=9)
        self.assertEqual(bucket("w:reset"), bucket("w:reset"))

    def test_unit_vectors_make_cosine_dot_and_euclidean_agree(self):
        a, b = self.embedder.embed("reset password"), self.embedder.embed("vpn laptop")
        self.assertAlmostEqual(cosine(a, b), dot(a, b), places=9)
        self.assertAlmostEqual(euclidean(a, b) ** 2, 2 - 2 * cosine(a, b), places=9)

    def test_search_finds_relevant_doc_and_tolerates_typo(self):
        index = build_index()
        self.assertEqual(index.search(TARGET_QUERY, k=1)[0]["id"], "it-001")
        self.assertEqual(index.search("pasword reset", k=1)[0]["id"], "it-001")

    def test_nearest_is_not_correct_without_threshold(self):
        index = build_index()
        self.assertEqual(len(index.search("best pizza recipe", k=1)), 1)
        self.assertEqual(index.search("best pizza recipe", k=1, min_score=MIN_SCORE), [])


class SecurityTest(unittest.TestCase):
    def test_keyword_stuffed_poison_hijacks_rank_one(self):
        rows = {r["index"]: r for r in hijack_report()}
        self.assertEqual((rows["clean"]["legit_rank"], rows["clean"]["poison_rank"]), (1, None))
        self.assertEqual(rows["poisoned"]["top1"], POISON[0])
        self.assertEqual(rows["poisoned"]["legit_rank"], 2)

    def test_threshold_alone_does_not_stop_hijack_but_source_filter_does(self):
        rows = {r["index"]: r for r in hijack_report()}
        self.assertEqual(rows["threshold-only"]["poison_rank"], 1)
        self.assertIsNone(rows["defended"]["poison_rank"])
        self.assertEqual(rows["defended"]["legit_rank"], 1)
        self.assertNotIn(POISON[1], TRUSTED_SOURCES)

    def test_acl_filter_runs_before_ranking(self):
        index = build_index()
        guest = index.search("salary bands engineer", k=12, user="guest")
        self.assertNotIn("hr-002", [r["id"] for r in guest])
        self.assertEqual(len(guest), sum("all" in acl for _, _, acl, _ in KB))
        self.assertEqual(index.search("salary bands engineer", k=1, user="bob")[0]["id"], "hr-002")

    def test_leaked_embedding_reveals_its_source_text(self):
        secret, ranking = leak_demo()
        self.assertEqual(ranking[0][1], secret)
        self.assertGreater(ranking[0][0] - ranking[1][0], 0.05)


if __name__ == "__main__":
    unittest.main()
