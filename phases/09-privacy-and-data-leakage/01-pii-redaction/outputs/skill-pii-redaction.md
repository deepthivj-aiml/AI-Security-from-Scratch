# Skill: PII Handling for LLM Apps

- [ ] Redact before the model call AND before logs/traces/analytics.
- [ ] Validate matches (Luhn, SSN rules) to limit false positives.
- [ ] Use stable placeholders; keep the vault per conversation and never send it to the model.
- [ ] Add NER for names/addresses; regex alone is not enough.
- [ ] Set retention limits on prompts and outputs; opt out of provider training.
- [ ] Test with a canary PII set and grep logs for it.
