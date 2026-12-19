import sys
import unittest

sys.dont_write_bytecode = True
from gateway import Chunk, Requester, content_digest, pre_filter, retrieve  # noqa: E402


def chunk(chunk_id, tenant, principals, score):
    text = f"{score}"
    return Chunk(chunk_id, tenant, tuple(principals), text, f"doc:{chunk_id}",
                 content_digest(text))


class StageOneTest(unittest.TestCase):
    def test_exact_tenant_and_explicit_acl_are_required(self):
        chunks = [
            chunk("allowed", "acme", ("eng",), 1),
            chunk("other-tenant", "other", ("eng",), 2),
            chunk("wrong-acl", "acme", ("finance",), 3),
            chunk("empty-acl", "acme", (), 4),
        ]
        self.assertEqual(
            [item.chunk_id for item in pre_filter(chunks, Requester("acme", ("eng",)))],
            ["allowed"],
        )

    def test_filtering_precedes_ranking_and_limit(self):
        chunks = [
            chunk("low", "acme", ("eng",), 1),
            chunk("private", "other", ("eng",), 100),
            chunk("high", "acme", ("eng",), 50),
        ]
        ranked = []

        def rank(item):
            ranked.append(item.chunk_id)
            return int(item.text)

        result = retrieve(chunks, Requester("acme", ("eng",)), rank, limit=1)
        self.assertEqual([item.chunk_id for item in result], ["high"])
        self.assertEqual(set(ranked), {"low", "high"})

    def test_invalid_limit_and_rank_fail_closed(self):
        requester = Requester("acme", ("eng",))
        for limit in (-1, True, 1.5):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                retrieve([], requester, lambda item: 0, limit)
        with self.assertRaises(ValueError):
            retrieve([], requester, None)


if __name__ == "__main__":
    unittest.main()
