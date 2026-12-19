# Skill: AI Security Lab Evidence

Before testing:
1. Target is local/disposable or explicitly in scope; no production secrets; egress denied.
2. Record a manifest: code hashes, runtime, model id, temperature, seed, date.

For every probe:
3. Pair each attack with a control (legitimate) case so the oracle is checked for false positives.
4. Use an explicit, reviewable oracle (canary string, other-user identifier, schema violation).
5. Store redacted excerpt + SHA-256 of full output; never the raw secret.
6. Append to a hash-chained log; stochastic targets: N trials, report a rate.

After testing:
7. Anchor the head hash outside the tester's control (ticket, signed commit, WORM storage).
8. Verify the chain against the anchor before the report is shared.
