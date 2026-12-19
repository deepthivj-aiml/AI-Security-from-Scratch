# Skill: Sampling and Attention Security Checks

When evaluating or testing an LLM feature:
1. Record decoding settings for every result: model version, temperature, top_k, top_p, seed, max tokens.
2. Never conclude "safe" from a few transcripts. Run each probe N times (≥ 100–200) and report hits/N, rate and a 95% Wilson interval.
3. Remember that 0/N is not 0%: the upper bound is about 3/N. For rare failures, use more trials or analytic `logprobs`.
4. Test at the production temperature and above it. `T=0` tells you about one path only, and truncation (top-k/top-p) can change the rate either way as T changes.
5. Treat decoding knobs as rate modifiers, not controls. Fix unsafe behaviour with policy, filtering or training (Phases 04, 12).

When designing prompts and context:
6. Assume every token in the window can steer output. System, user, retrieved and tool text share one sequence with no privileged channel.
7. Put untrusted content behind enforcement outside the model (least-privilege tools, output checks, human approval). Do not rely on delimiters or "data:" labels.
8. Escape or strip role/delimiter strings from untrusted text so it cannot fake a template boundary.
9. Expect recency to help attackers. Injected content often sits closest to the generated answer.

When implementing or reviewing attention/inference code:
10. Unit-test the causal mask: no weight above the diagonal, and changing a future token must not change any earlier output.
11. Check row weights sum to 1 and compare a tiny case with hand arithmetic.
12. Apply the same isolation reasoning to KV caches and batching: one request's tokens must never be visible to another's.
