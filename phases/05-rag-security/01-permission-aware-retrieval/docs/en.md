# Permission-Aware Retrieval

## The Problem
A RAG app embeds every document into one index. An employee asks "what is the CEO salary?" and the retriever returns the payroll file, because it's the best match. Telling the model "do not reveal confidential data" doesn't fix this: the data is already in its context, and one injection or jailbreak gets it out.

## The Concept

Retrieval is an authorization decision, not only a ranking problem. Filter by
the authenticated tenant and groups before scoring or applying top-k. This
keeps restricted documents out of the candidate set rather than asking a
language model to forget them later.

## Build It
`code/main.py` builds a bag-of-words cosine retriever over documents that carry an ACL (`allowed` groups), with three retrieval strategies:

| Strategy | Leaks? | Problem |
|---|---|---|
| `naive_retrieve` | yes | ignores the caller |
| `post_filter_retrieve` | no | top-k first, then filter, so users get too few results |
| `pre_filter_retrieve` | no | filters by ACL *before* ranking; correct and complete |

```bash
python3 code/main.py
```

## Prove It
```bash
cd code && python3 -m unittest discover -s tests
```
The tests show that naive retrieval leaks payroll, that neither filter ever returns a forbidden doc, that post-filtering starves results and that HR still gets payroll.

## Use It
Vector databases support metadata filters (Pinecone, Weaviate, pgvector `WHERE`, Elasticsearch document-level security). Put the user's groups or tenant ID in the filter at **query time**, sourced from your auth system, never from the prompt. For many tenants, use separate indexes or namespaces.

## Exercises

1. Add a second tenant with the same group names.
2. Model a permission change and refresh the indexed ACL.
3. Add a citation object bound to the approved chunk digest.

## What This Does Not Protect
ACL metadata copied at ingestion goes stale when permissions change, so re-sync it or check at read time. Summaries and caches built from restricted docs carry the same restriction. This lesson doesn't cover poisoned documents that an authorized user can see (lesson 04/02).
