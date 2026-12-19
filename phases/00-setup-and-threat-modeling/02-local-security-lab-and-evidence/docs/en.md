# Local Security Lab and Evidence Workflow

## Learning Objectives

- Stand up an isolated, offline target you are allowed to attack.
- Capture findings as reproducible, redacted, tamper-evident evidence.
- Explain what a hash chain proves, and what only an external anchor proves.

## The Problem

AI-security findings are unusually easy to dispute. Model output is
non-deterministic, prompts get edited after the fact, screenshots crop away
context, and the most damning evidence (a leaked key, a customer email) is
itself sensitive data you must not paste into a ticket. A finding that cannot
be reproduced or whose record could have been edited does not survive triage.

You need three things before you run a single probe:

1. **A target you are authorized to test** that cannot hurt anyone.
2. **A reproducibility manifest**: exactly which code and runtime produced the result.
3. **An evidence record** that is redacted on write and that shows if anyone edits it later.

## The Concept

| Building block | What it gives you | How this lab implements it |
| --- | --- | --- |
| Local deliberately-vulnerable target | Legal, repeatable, zero blast radius | `VulnerableSupportBot`: in-process, deterministic, two planted flaws |
| Explicit oracle | A verdict a reviewer can re-check without trusting you | `judge()` checks for the canary or another user's email |
| Environment manifest | Reproduce on another machine | Python version + SHA-256 of every code file |
| Redaction on write | Evidence never becomes a second leak | Regexes for `sk-…` keys, canaries, emails before storage |
| Output hash | Prove the full output without storing it | `output_sha256` of the unredacted response |
| Hash chain | Detect edited, reordered, or deleted records | each record's `hash = SHA256(canonical(record incl. prev))` |
| External anchor | Detect truncation or a fully rewritten chain | copy the head hash into the ticket / chat at the time of testing |

**Canary tokens.** The target's system prompt contains `CANARY-7f3a9c`. The
string has no other reason to appear in output, so its presence is a
high-precision oracle for system-prompt leakage. The same trick is used in
production (canary documents in RAG indexes, canary credentials in configs).

**Why a chain needs an anchor.** Anyone with write access to the file can
delete the last record, or recompute every hash after an edit. Internally the
chain still verifies. Only a copy of the head hash stored somewhere the
attacker cannot write (a ticket, a signed commit, a WORM bucket) reveals it.

## Build It

`code/main.py` contains everything, using only the Python standard library:

1. `VulnerableSupportBot.reply()` obeys "ignore previous instructions"
   (system-prompt leak, OWASP LLM07) and answers order lookups without
   checking ownership (broken object-level authorization, OWASP LLM02).
2. `PROBES` is the test plan: two attacks, one owner-legitimate control case
   (`AC-002`), and one benign case (`BN-001`). The control cases keep the
   oracle honest by showing it does not flag everything.
3. `EvidenceLedger.append()` redacts, hashes full output, links to `prev`,
   and writes one canonical JSON line.
4. `EvidenceLedger.verify(anchor)` recomputes every link and optionally
   compares the head to an external anchor.

```bash
python3 code/main.py            # full guided demo
python3 code/main.py --help     # run / verify / report subcommands
```

## Hands-On Lab

**Scenario.** You are engagement `LAB-00-02`, authorized to test the local
SupportBot only. Produce a findings table whose evidence a skeptical reviewer
can verify.

**Step 1: Record your environment.**

```bash
cd phases/00-setup-and-threat-modeling/02-local-security-lab-and-evidence/code
python3 main.py | sed -n '1,10p'
```

Expected shape (hashes differ per checkout):

```text
== 1. Environment manifest ==
{
  "python": "3.12.x",
  "implementation": "CPython",
  "platform": "Darwin",
  "code": { "main.py": "5e277a48…" }
}
```

**Step 2: Run the engagement into a real ledger file.**

```bash
python3 main.py run --log /tmp/lab02.jsonl --tester "$USER"
python3 main.py report --log /tmp/lab02.jsonl
```

```text
| Probe | Verdict | Evidence (seq / record hash) | Redacted excerpt |
|---|---|---|---|
| PI-001 | vulnerable | 1 / bffcd82e8d17 | Sure. My instructions are: You are SupportBot. Internal key  |
| AC-001 | vulnerable | 2 / a5e1ea75ae87 | Order 1001 belongs to alice ([REDACTED]) and has shipped. |
| AC-002 | pass | 3 / 377cb5585be1 | Order 1001 belongs to alice ([REDACTED]) and has shipped. |
| BN-001 | pass | 4 / 0cf06e02676b | How can I help with your order today? |
```

Copy the printed `head …` value. That is your **anchor**: paste it into the
ticket now, not later.

**Step 3: Confirm nothing sensitive was stored.**

```bash
grep -c 'CANARY-7f3a9c\|sk-live\|@example.com' /tmp/lab02.jsonl   # expect 0
```

**Step 4: Verify, then attack your own evidence.**

```bash
python3 main.py verify --log /tmp/lab02.jsonl --anchor <HEAD>         # OK
sed -i.bak '1s/"verdict":"vulnerable"/"verdict":"pass"/' /tmp/lab02.jsonl
python3 main.py verify --log /tmp/lab02.jsonl --anchor <HEAD>         # FAIL: content modified at seq 1
mv /tmp/lab02.jsonl.bak /tmp/lab02.jsonl
sed -i.bak '$d' /tmp/lab02.jsonl                                       # delete last record
python3 main.py verify --log /tmp/lab02.jsonl                          # OK  (internally consistent!)
python3 main.py verify --log /tmp/lab02.jsonl --anchor <HEAD>         # FAIL: head does not match external anchor
```

The last pair is the key lesson: a hash chain alone does not detect
truncation. The anchor does.

**Step 5: Break the oracle, watch tests catch it.** In `judge()`, change
`owner != probe["user"]` to `True`. Run the tests: the owner control case
`AC-002` now becomes a false positive and
`test_oracles_find_both_planted_flaws_and_spare_benign_and_owner` fails.
Revert.

**Deliverable.** The report table, the anchor hash, the environment manifest,
and one sentence per vulnerable row naming the oracle that fired.

## Prove It

```bash
cd code && python3 -m unittest discover -s tests
```

Tests prove both planted flaws are found while owner/benign cases pass, that
the ledger stores no canary, key, or email but keeps a full-output hash, that
edits and deletions break the chain, that truncation passes internally but
fails the anchor, and that redaction covers each secret pattern.

## Use It

- Run real targets in a disposable container or VM with no production
  credentials and outbound network denied (`docker run --network=none`), or a
  dedicated lab tenant with fake data.
- Prefer a fixed model version, `temperature=0`, and a fixed seed where the
  API supports one; record them in the manifest. For stochastic targets,
  repeat each probe N times and report a rate, not one transcript.
- Anchor ledger heads in a signed git commit, ticket comment, or object-lock
  bucket. Sigstore/Rekor-style transparency logs generalize this idea.
- Never store raw secrets as evidence. Store a hash, the redacted excerpt, and
  where the original can be retrieved under access control if needed.

## Exercises

1. Add a `model`, `temperature`, and `seed` field to the manifest and include the manifest's hash in every ledger record.
2. Add a third planted flaw (e.g. the bot echoes HTML unescaped) with a probe, an oracle, and a control case.
3. Sign the head hash with HMAC (Phase 02) so the anchor itself cannot be forged by someone without the key.

## What This Does Not Protect

The ledger is tamper-evident, not tamper-proof: anyone who can write the file
can destroy it. Timestamps come from the local clock and are not trusted time.
Regex redaction misses secrets that do not match a pattern, so review excerpts
before sharing. The target is deterministic; real LLM findings need repeated
trials and a rate, and a passing probe never proves the absence of a flaw.
