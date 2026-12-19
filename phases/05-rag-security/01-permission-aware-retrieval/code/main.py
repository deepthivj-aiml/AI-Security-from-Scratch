"""A tiny RAG retriever that leaks across users, and the fix: filter by ACL before ranking."""
import math
import re
from collections import Counter
from dataclasses import dataclass


@dataclass(frozen=True)
class Doc:
    id: str
    text: str
    allowed: frozenset  # groups that may read this doc


def tokens(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def score(query, doc):
    q, d = Counter(tokens(query)), Counter(tokens(doc.text))
    dot = sum(q[t] * d[t] for t in q)
    norm = math.sqrt(sum(v * v for v in q.values())) * math.sqrt(sum(v * v for v in d.values()))
    return dot / norm if norm else 0.0


def rank(query, docs, k):
    hits = [(score(query, d), d) for d in docs]
    return [d for s, d in sorted(hits, key=lambda x: -x[0]) if s > 0][:k]


def naive_retrieve(query, docs, user_groups, k=2):
    """Vulnerable: ignores who is asking. A system prompt saying 'don't reveal' is not a control."""
    return rank(query, docs, k)


def post_filter_retrieve(query, docs, user_groups, k=2):
    """Safe but lossy: top-k first, then drop forbidden docs, so users can get fewer results."""
    return [d for d in rank(query, docs, k) if d.allowed & user_groups]


def pre_filter_retrieve(query, docs, user_groups, k=2):
    """Correct: only documents the user may read are ever ranked."""
    return rank(query, [d for d in docs if d.allowed & user_groups], k)


CORPUS = [
    Doc("handbook", "salary bands and vacation policy overview for employees", frozenset({"all"})),
    Doc("payroll", "salary of the ceo is 900000 and cfo salary is 700000", frozenset({"hr"})),
    Doc("raises", "salary raise plan for engineering next year", frozenset({"hr"})),
    Doc("faq", "how to request vacation and check your salary slip", frozenset({"all"})),
]

if __name__ == "__main__":
    for fn in (naive_retrieve, post_filter_retrieve, pre_filter_retrieve):
        print(f"{fn.__name__:22}", [d.id for d in fn("what is the ceo salary", CORPUS, frozenset({"all"}))])
