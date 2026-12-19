# Record Bounded Audit Evidence

**Stage 4 of 4. Python.**

Implement `audit` with the exact schema:

`schema`, `user`, `tool`, `action`, `call_hash`, `allowed`, `reason`.

Bound string lengths, retain a stable SHA-256 call hash, and omit the raw body
and resource. A denied decision must produce the same inspectable evidence
shape as an allowed one.

```bash
python3 scripts/project_test.py tool-call-firewall --all --path learning-artifacts/tool-call-firewall --strict
```

The final grader runs all four cumulative stages.
