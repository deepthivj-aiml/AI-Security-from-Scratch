# Validate an Unambiguous Call Envelope

**Stage 1 of 4. Python.**

Implement `parse_call(text, max_bytes=2048)`. Accept only a JSON object with the
fields `user`, `tool`, `action`, `resource`, and `body`. Enforce the byte limit,
string types, exact field names, and the absence of control characters in
identity and operation fields.

Do not accept an `approved` field from model output. The parser's job is to
create typed data, not to authorize it.

```bash
python3 scripts/project_test.py tool-call-firewall --init learning-artifacts/tool-call-firewall
python3 scripts/project_test.py tool-call-firewall --stage 1 --path learning-artifacts/tool-call-firewall
```

When Stage 1 passes, malformed JSON, overlong input, extra fields, and a
newline in a resource are rejected.
