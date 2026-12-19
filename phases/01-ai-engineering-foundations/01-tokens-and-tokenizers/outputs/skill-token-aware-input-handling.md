# Skill: Token-Aware Input Handling

Tokenizer facts to rely on:
1. Models consume token IDs from a specific tokenizer; count, budget and bill with that exact tokenizer (tiktoken / HF `tokenizers` / provider count API), never characters or words.
2. Byte-level tokenizers must round-trip: test `decode(encode(x)) == x` on emoji, ZWJ sequences, mixed scripts, combining marks, BOM, invalid UTF-8 and seeded random bytes.
3. Never allow special/control tokens (`<|endoftext|>`, role markers) to be encoded from untrusted text.

Before any text filter or classifier:
4. Normalize a matching copy: Unicode NFKC -> drop category Cf (zero-width, soft hyphen, BOM, bidi controls) -> casefold -> collapse whitespace; also match a space-squashed copy for letter-spacing.
5. Keep the original for the model and logs; log both original and normalized forms of blocked inputs.
6. Test with obfuscated variants (zero-width, soft hyphen, fullwidth, math alphanumerics, NBSP/tabs, letter-spaced) and a benign control; record known gaps (confusables such as Cyrillic "о") explicitly in tests.
7. Treat keyword filters as a tripwire, not a defence; pair with injection detection (Phase 03) and output checks (Phase 04).

When assembling context:
8. Reserve output tokens first; system prompt and current user turn are mandatory; refuse if they do not fit.
9. Spend only the remaining budget on untrusted content (retrieved docs, tool output, old turns); truncate or drop it first, never the system prompt.
10. Truncate on token boundaries, repair partial UTF-8 (`errors="ignore"`), re-count the final rendered prompt and assert it is within budget.
11. Alert on unusual tokens-per-character ratios: they flag obfuscation and cost abuse.
