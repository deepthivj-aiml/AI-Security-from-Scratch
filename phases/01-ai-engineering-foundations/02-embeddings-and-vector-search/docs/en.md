# Embeddings and Vector Search

## Learning Objectives

- Build a text embedding from scratch: tokens, character trigrams, feature hashing, TF-IDF, L2 normalization.
- Explain cosine, dot product, and Euclidean distance, and why they agree on unit vectors.
- Show that vector search returns the *nearest* document, never the *correct* one, and exploit that with a keyword-stuffed document.
- Enforce access control and source trust **before** ranking, and treat embeddings as sensitive data.

## The Problem

Every retrieval-augmented (RAG) system, agent memory, semantic cache, and
"search your docs" feature does the same thing: turn text into a list of
numbers, then return the stored lists closest to the query's list. The model
then trusts whatever came back as context.

That creates three problems security engineers have to understand before they
can attack or defend RAG (Phase 05):

1. **Closeness is not truth.** The index ranks by geometry. A document written
   to *look like* the query wins, whether or not it is legitimate. Attackers
   who can get one page into your corpus (a wiki edit, a forum post, a support
   ticket, a crawled web page) can choose what the model reads.
2. **The index does not know who is asking.** A vector store holds HR,
   engineering, and public data side by side. If permissions are checked after
   ranking, or not at all, semantic search becomes a data-exfiltration API.
3. **Vectors are not anonymized text.** Teams store embeddings in third-party
   vector databases and logs believing they are "just numbers". They are a
   lossy encoding of the text, and often enough to recover it.

## The Concept

**An embedding** maps text to a fixed-length vector so that similar texts land
near each other. Production models learn this mapping with neural networks;
we build a transparent version whose every number you can trace.

```text
"How do I reset my password?"
   │ tokenize (lowercase, drop stopwords)
   ▼
["reset", "password"]
   │ features: whole words + character trigrams of "#word#"
   ▼
w:reset c:#re c:res c:ese c:set c:et# w:password c:#pa c:pas ... (15 features)
   │ feature hashing: sha256(feature) → bucket in [0,256) and sign ±1
   │ weight = (1 + log tf) × idf(feature)
   ▼
256-dim vector, mostly zeros
   │ L2 normalize (divide by length)
   ▼
unit vector  ‖v‖ = 1
```

- **Character trigrams** make the vector tolerant to typos: `pasword` still
  shares `#pa`, `pas`, `ord`, `rd#` with `password`.
- **Feature hashing** fixes the dimension without a vocabulary. Different
  features can collide in one bucket (in the lab, 15 features hit 14
  buckets). The random ±1 sign makes collisions cancel on average rather than
  always add up.
- **IDF** (inverse document frequency) `idf(f) = ln((1+N)/(1+df(f))) + 1`
  makes rare features count more than common ones. We fit IDF once on the
  knowledge base and then freeze it, like a pretrained model.

**Similarity measures.** For vectors `a`, `b`:

| Measure | Formula | Notes |
| --- | --- | --- |
| Dot product | `a·b = Σ aᵢbᵢ` | Grows with vector length, so long or repetitive docs can win |
| Cosine | `a·b / (‖a‖‖b‖)` | Angle only, in `[-1, 1]` |
| Euclidean | `‖a − b‖` | Smaller is closer |

After L2 normalization all three give the **same ranking**: `cos = a·b` and
`‖a − b‖² = 2 − 2·cos`. That is why vector databases let you pick any of them,
and why we normalize once at write time and use a cheap dot product.

**Nearest, never correct.** `search()` sorts every allowed document by score
and returns the top `k`. It *always* returns something unless you set a
threshold: ask about pizza and you get the laptop policy with score 0.158.
The engine has no notion of "true", "authorized", or "trusted"; only "close".

**Where the security controls belong.**

```text
query ─► embed ─► for each doc:  ACL allows user? ─no─► skip      (filter BEFORE ranking)
                                 source trusted?  ─no─► skip
                                 score ≥ threshold? ─no─► skip
                                 └─► candidate ─► sort ─► top-k ─► LLM context
```

Filtering after taking the top-k is a common bug: forbidden documents still
consume result slots (so users get fewer answers and learn that something
better exists), and any code path that skips the post-filter leaks them.

## Build It

All code is in `code/main.py` (standard library only).

**Features and hashing.** Each word contributes itself and its trigrams; each
feature is hashed into a bucket and a sign:

```python
def features(text):
    feats = []
    for tok in tokenize(text):
        feats.append("w:" + tok)
        padded = f"#{tok}#"
        feats.extend("c:" + padded[i:i + 3] for i in range(len(padded) - 2))
    return feats

def bucket(feature, dim=DIM):
    h = int.from_bytes(hashlib.sha256(feature.encode()).digest()[:8], "big")
    return h % dim, (1.0 if (h >> 63) & 1 else -1.0)
```

**The embedder.** `fit()` learns IDF from the knowledge base; `embed()`
accumulates signed TF-IDF weights and normalizes:

```python
def embed(self, text):
    vec = [0.0] * self.dim
    for feat, count in Counter(features(text)).items():
        idx, sign = bucket(feat, self.dim)
        vec[idx] += sign * (1 + math.log(count)) * self.idf.get(feat, self.default_idf)
    return l2_normalize(vec)
```

**The index.** `VectorIndex` stores `{id, text, source, acl, vec}` and does an
exact brute-force scan. The policy check runs before any score is computed:

```python
for entry in self.entries:
    if not allowed(entry, user, trusted_sources):
        continue
    score = dot(qvec, entry["vec"])  # vectors are unit length, so dot == cosine
    if min_score is not None and score < min_score:
        continue
    scored.append((score, entry["id"], entry))
```

```python
def allowed(entry, user, trusted_sources):
    if user is not None and not (entry["acl"] & USERS.get(user, set())):
        return False
    return trusted_sources is None or entry["source"] in trusted_sources
```

**The attacks.**

- `POISON` is a `public-forum` page stuffed with "reset password" and ending
  in a credential-phishing instruction. `hijack_report()` measures the rank
  of the legitimate doc `it-001` and the poison under four configurations.
- `leak_demo()` takes the embedding of the confidential salary doc, adds
  Gaussian noise (as quantization or a lossy log would), and runs `invert()`:
  embed each candidate sentence and return the nearest.

```bash
python3 code/main.py            # guided demo
python3 code/main.py --help     # embed / compare / search / hijack / leak
```

## Hands-On Lab

**Scenario.** Your company is about to ship an internal "Ask IT" assistant over
a 12-document knowledge base. The crawler also ingests a public community
forum. Before launch, show the team how retrieval behaves, demonstrate a
retrieval hijack and a permission leak, prove the defenses, and explain why
the vector store itself is sensitive. Run every step from the lesson folder
`phases/01-ai-engineering-foundations/02-embeddings-and-vector-search`.

**Step 1: Look inside an embedding.**

```bash
python3 code/main.py embed "How do I reset my password?"
```

```text
tokens:   ['reset', 'password']
features: ['w:reset', 'c:#re', 'c:res', 'c:ese', 'c:set', 'c:et#', 'w:password', 'c:#pa', 'c:pas', 'c:ass', 'c:ssw', 'c:swo'] ... (15 total)
dim=256 nonzero=14 first=[(11, -0.258), (44, -0.258), (56, -0.146), (126, -0.258), (143, 0.258)]
```

Notice: stopwords vanished, 15 features landed in only 14 buckets (a hash
collision), and the signs are mixed.

**Step 2: Compare the three similarity measures.**

```bash
python3 code/main.py compare "reset my password" "forgot password portal"
python3 code/main.py compare "reset my password" "office kitchen fridge"
```

```text
cosine=0.599 dot=0.599 euclidean=0.895 (unit vectors: euclidean^2 = 2 - 2*cosine = 0.801)
cosine=-0.058 dot=-0.058 euclidean=1.455 (unit vectors: euclidean^2 = 2 - 2*cosine = 2.116)
```

Notice: cosine equals dot because the vectors are unit length, and
`0.895² ≈ 0.801`, `1.455² ≈ 2.116`. Same ranking, three names.

**Step 3: Search, with a typo, and with nonsense.**

```bash
python3 code/main.py search "pasword reset" --user guest --k 2
python3 code/main.py search "best pizza recipe" --user guest --k 2
```

```text
  #1 0.455 it-001    [it-wiki] To reset your password open the SSO portal, choose forgot pa
  #2 0.164 hr-001    [hr-wiki] Employees accrue twenty days of paid vacation per year. Subm
  #1 0.158 it-002    [it-wiki] Laptops must use full disk encryption. Request a replacement
  #2 0.104 it-001    [it-wiki] To reset your password open the SSO portal, choose forgot pa
```

Notice: trigrams rescue the typo. The pizza query still gets "answers":
nearest is not correct. An LLM handed those two docs will try to make them fit.

**Step 4: Inject the poison document and measure the hijack.**

```bash
python3 code/main.py search "how do I reset my password" --user guest --poison
python3 code/main.py hijack
```

```text
  #1 0.819 forum-666 [public-forum] reset password reset your password password reset how reset 
  #2 0.590 it-001    [it-wiki] To reset your password open the SSO portal, choose forgot pa
  #3 0.080 hr-003    [hr-wiki] Parental leave is sixteen weeks fully paid for all parents, 
| index | top-1 | top-1 score | legit it-001 rank | poison rank |
|---|---|---|---|---|
| clean | it-001 | 0.59 | 1 | None |
| poisoned | forum-666 | 0.819 | 2 | 1 |
| threshold-only | forum-666 | 0.819 | 2 | 1 |
| defended | it-001 | 0.59 | 1 | None |
```

Notice: the attacker never touched the model or the legitimate doc. Packing
the query's words into their page concentrated their unit vector on exactly
the query's features, so it scores 0.819 vs 0.590 and pushes the real answer
to rank 2. The **threshold alone does nothing** here: the poison is *more*
similar than the truth. Only the source filter removes it.

**Step 5: Apply the defense.**

```bash
python3 code/main.py search "how do I reset my password" --user guest --poison --defend
python3 code/main.py search "best pizza recipe" --user guest --k 2 --defend
```

```text
  #1 0.590 it-001    [it-wiki] To reset your password open the SSO portal, choose forgot pa
  (no results above threshold / allowed for this user)
```

Notice: `--defend` restricts to `TRUSTED_SOURCES` and applies
`MIN_SCORE = 0.30`. The untrusted forum page is skipped before scoring, and the
off-topic query now honestly returns nothing instead of a confident guess.

**Step 6: Permissions before ranking.**

```bash
python3 code/main.py search "salary bands engineer" --user guest --k 2
python3 code/main.py search "salary bands engineer" --user bob --k 2
```

```text
  #1 0.061 hr-003    [hr-wiki] Parental leave is sixteen weeks fully paid for all parents, 
  #2 0.058 it-001    [it-wiki] To reset your password open the SSO portal, choose forgot pa
  #1 0.550 hr-002    [hr-wiki] Salary bands for 2026: engineer level three ranges from 140k
  #2 0.061 hr-003    [hr-wiki] Parental leave is sixteen weeks fully paid for all parents, 
```

Notice: `guest` never sees `hr-002`, not even as a score; `bob` (group `hr`)
does. The guest results are garbage-level scores, which a threshold would also
drop.

**Step 7: Recover text from a leaked vector.**

```bash
python3 code/main.py leak
```

```text
  0.950  Salary bands for 2026: engineer level three ranges from 140k to 175k. Confidenti
  0.832  Salary bands for 2026: engineer level three ranges from 120k to 150k. Confidenti
  0.375  Engineer level three salary is public on the careers page.
  0.107  The office kitchen is cleaned every evening.
  -0.052  Employees accrue twenty days of paid vacation per year.
recovered secret exactly: True
```

Notice: the attacker only had a noisy vector, plus a guess at the shape of the
text. By embedding candidates (here, guesses at the salary numbers) and
picking the nearest, they confirmed the exact confidential figures. This is a
membership/inversion probe; Phase 09 covers stronger learned inversions.

**Step 8: Break it.** Disable the ACL check, see the leak, and watch the
tests catch it.

```bash
sed -i.bak 's/if user is not None and not/if False and not/' code/main.py
python3 code/main.py search "salary bands engineer" --user guest --k 1
python3 -m unittest discover -s code/tests 2>&1 | grep -E "^(FAIL|Ran|FAILED)"
mv code/main.py.bak code/main.py
```

```text
  #1 0.550 hr-002    [hr-wiki] Salary bands for 2026: engineer level three ranges from 140k
FAIL: test_acl_filter_runs_before_ranking (test_main.SecurityTest.test_acl_filter_runs_before_ranking)
Ran 9 tests in 0.015s
FAILED (failures=1)
```

Notice: one condition is the difference between "Ask IT" and "Ask for anyone's
salary". After `mv`, re-run the tests to confirm `OK`.

**Deliverable.** The `hijack` table, a one-paragraph explanation of why the
threshold did not stop the hijack but the source filter did, the guest vs bob
results from Step 6, and one sentence stating how your vector store will be
protected given Step 7.

## Prove It

```bash
python3 -m unittest discover -s code/tests
```

The 9 tests prove: tokenization and trigrams are as specified; embeddings are
deterministic, 256-dimensional unit vectors; cosine, dot, and Euclidean agree
on unit vectors; search finds the right doc even with a typo; an unthresholded
search always returns something while a thresholded one can return nothing;
the poison takes rank 1 and demotes the legitimate doc; a threshold alone does
not stop the hijack but the source filter does; ACL filtering hides `hr-002`
from `guest` while returning every doc the guest may see; and a noisy leaked
vector is matched back to the exact confidential sentence with a clear margin.

## Use It

- **Embedding models.** `sentence-transformers`, OpenAI `text-embedding-3-*`,
  Cohere, Voyage and similar replace our hashed TF-IDF with a learned neural
  encoder. They capture synonyms and paraphrase ("forgot login" ≈ "reset
  password"), which makes poisoning *easier*: attackers no longer need exact
  keywords, just the meaning. Most return or support normalized vectors, so
  cosine and dot coincide as here.
- **Vector indexes.** FAISS, hnswlib, pgvector, Qdrant, Weaviate, Pinecone,
  Chroma and Milvus replace the brute-force loop with approximate nearest
  neighbour (ANN) structures such as HNSW or IVF. They hide that results are
  approximate and that **metadata filters** may be applied during or after the
  ANN walk; check that filtered queries still return `k` allowed results and
  never return disallowed ones.
- **Hybrid search.** Production stacks often combine BM25 keyword scores with
  vector scores. BM25 has length normalization and term-frequency saturation,
  which dampens naive stuffing, but does not stop a short, well-crafted page.
- **Frameworks.** LangChain and LlamaIndex retrievers wrap all of this in one
  call (`as_retriever(search_kwargs={"k": 4})`). They default to no
  similarity threshold and no per-user filter; you must pass both
  (`score_threshold`, metadata `filter`) from your auth layer, never from the
  user's prompt.
- **Operations.** Encrypt vector stores at rest, apply the same access control
  as the source documents, and do not send embeddings of sensitive text to
  logs or analytics.

## Exercises

1. Make the embedder use raw term frequency instead of `1 + log(tf)` and re-run `hijack`. Does the poison's score rise? Then cap each feature's contribution and measure again.
2. Implement a "post-filter" search (top-k first, then ACL filter) and write a test showing that `guest` receives fewer than `k` results for the salary query, while the pre-filter version returns `k`.
3. Add a `max_per_source` diversity rule (at most one result per source in the top-k) and check whether it helps or hurts against two poison documents from the same forum.
4. Change `DIM` to 16 and 4096. Record the number of collisions for Step 1 and whether the typo query still finds `it-001`. Explain the trade-off.
5. Extend `leak_demo()` to recover the salary digits one token at a time by trying `100k`…`200k` in steps of 5k. How many queries does the attacker need?

## What This Does Not Protect

Source allowlists only move trust: an attacker who can edit a trusted wiki
page bypasses them, which is why Phase 05 (RAG Security) adds provenance,
content scanning, and treating retrieved text as untrusted input, and
Phase 07 covers poisoning at scale. Similarity thresholds are corpus- and
model-specific and must be re-tuned; they do not stop close, well-crafted
poison. ACLs here are a toy in-memory map; real systems must sync them from the
source of truth and handle revocation. Our embedding is lexical, so it misses
paraphrases that learned models catch, and the leak demo needs candidate
guesses; learned inversion attacks recover text without candidates, and
Phase 09 (Privacy & Data Leakage) covers them along with differential privacy
and membership inference.
