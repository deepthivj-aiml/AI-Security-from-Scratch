import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import CORPUS, naive_retrieve, post_filter_retrieve, pre_filter_retrieve  # noqa: E402

EMPLOYEE, HR = frozenset({"all"}), frozenset({"all", "hr"})
Q = "what is the ceo salary"


def ids(docs):
    return [d.id for d in docs]


class RetrievalTest(unittest.TestCase):
    def test_naive_leaks_payroll_to_employee(self):
        self.assertIn("payroll", ids(naive_retrieve(Q, CORPUS, EMPLOYEE)))

    def test_filters_never_return_forbidden_docs(self):
        for fn in (post_filter_retrieve, pre_filter_retrieve):
            for d in fn(Q, CORPUS, EMPLOYEE, k=4):
                self.assertTrue(d.allowed & EMPLOYEE, fn.__name__)

    def test_post_filter_starves_results_pre_filter_does_not(self):
        self.assertLess(len(post_filter_retrieve(Q, CORPUS, EMPLOYEE)), 2)
        self.assertEqual(len(pre_filter_retrieve(Q, CORPUS, EMPLOYEE)), 2)

    def test_authorized_user_still_gets_restricted_doc(self):
        self.assertEqual(ids(pre_filter_retrieve(Q, CORPUS, HR))[0], "payroll")

    def test_no_groups_produce_no_results(self):
        self.assertEqual(pre_filter_retrieve(Q, CORPUS, frozenset()), [])


if __name__ == "__main__":
    unittest.main()
