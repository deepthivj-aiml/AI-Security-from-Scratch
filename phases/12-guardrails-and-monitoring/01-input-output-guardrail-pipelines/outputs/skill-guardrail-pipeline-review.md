# Skill: Review an AI Guardrail Pipeline

- Validate request shape, normalize text, and cap encoded bytes before expensive work.
- Keep policy decisions outside model confidence and prompt wording.
- Allowlist supported operations; use authorization for principal and resource access.
- Parse model output against an exact schema with size and collection limits.
- Validate citations against the authorized retrieval set for this request.
- Fail closed on malformed output and unexpected validation failures.
- Check sensitive-data signals before returning or rendering content.
- Encode output for the exact sink; do not reuse HTML encoding for SQL, shell, or URLs.
- Preserve stage-level outcomes and policy versions without logging raw secrets or unnecessary prompts.
- Measure false positives, false negatives, latency, failures, and benign utility by stage.
- Test both blocked attacks and allowed benign requests before changing thresholds.
