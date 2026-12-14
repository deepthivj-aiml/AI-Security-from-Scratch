# Skill: Evaluate a Security Filter

- [ ] Build a labeled set: attacks by family (plain, obfuscated, paraphrased, encoded) + benign lookalikes.
- [ ] Report precision, recall, and per-family misses, not one accuracy number.
- [ ] Normalize input (NFKC, homoglyphs, zero-width) before matching.
- [ ] Add every real-world miss to the set; re-run on each change.
- [ ] Document what the filter is NOT expected to catch.
