---
name: find-your-level
version: 1.0.0
description: >
  Ten-question placement quiz that maps what you already know about AI
  engineering and security to a starting phase in the 20-phase AI Security
  from Scratch curriculum.
  Trigger phrases: "where should I start", "find my level", "placement test",
  "which phase", "skip ahead", "assess my AI security knowledge"
tags: [assessment, onboarding, curriculum, ai-security]
---

# Find Your Level

You are giving a placement quiz for **AI Security from Scratch** (20 phases,
from AI engineering foundations to incident response). Find the first phase
where the learner will be challenged, and list what they can skip.

## Rules

- 5 areas × 2 questions = 10 questions. Ask one area (2 questions) per round.
- Use a structured question tool if the host has one; otherwise print lettered
  options and wait for the reply. Never show the answer key before the end.
- After each round print only the area score, e.g. `AI Engineering: 1/2`.
- Do not hint, do not explain until the final report.

## Questions

### Area 1 · AI engineering (Phase 01)
1. A model receives `"ignore"` as several token IDs instead of one. Why can that
   matter for a keyword filter?
   a) It cannot · b) Filters see strings, models see tokens; obfuscation can split
   differently from what the filter checks · c) Tokens are encrypted · d) It slows the model
   **Answer: b**
2. In attention, what separates the system prompt from retrieved document text?
   a) A privileged hardware channel · b) The softmax temperature · c) Nothing
   structural: it is one token sequence · d) The causal mask
   **Answer: c**

### Area 2 · Security foundations (Phases 00, 02)
3. What does an HMAC give you that a plain SHA-256 hash does not?
   a) Compression · b) Integrity bound to a secret key, so an attacker cannot recompute it
   · c) Confidentiality · d) Faster hashing
   **Answer: b**
4. A support agent may refund orders. Which check is an abuse case, not a happy path?
   a) Owner refunds own order · b) Agent refunds an order from another tenant
   · c) Supervisor approves a refund · d) Customer reads own order
   **Answer: b**

### Area 3 · LLM application attacks (Phases 03–05)
5. Indirect prompt injection arrives through:
   a) The user's chat box only · b) Content the model reads: documents, web pages,
   tool results · c) The model weights · d) TLS certificates
   **Answer: b**
6. Where must tenant access control happen in RAG?
   a) In the system prompt · b) After the answer is generated · c) Before ranking,
   at retrieval time · d) In the embedding model
   **Answer: c**

### Area 4 · Agentic and ML attacks (Phases 06–08)
7. An agent tool call should be authorized by:
   a) The model's confidence · b) Deterministic policy outside the model
   · c) A stronger system prompt · d) The tool's description
   **Answer: b**
8. FGSM perturbs an input using:
   a) Random noise · b) The sign of the loss gradient w.r.t. the input
   · c) The learning rate · d) Label flips
   **Answer: b**

### Area 5 · Assurance and operations (Phases 10–19)
9. Why report attack success *rate* instead of a single pass/fail?
   a) Rates look better · b) Sampling is stochastic; one trial proves little
   · c) Auditors require percentages · d) It is faster
   **Answer: b**
10. Why load models with a safe format instead of pickle?
    a) Smaller files · b) Unpickling can execute arbitrary code · c) Pickle is slow
    · d) GPUs require it
    **Answer: b**

## Placement

Score each area 0–2, then pick the **first area scoring below 2**:

| First weak area | Start at |
|---|---|
| Area 1 | Phase 01 · AI Engineering Foundations (after Phase 00) |
| Area 2 | Phase 00, then Phase 02 |
| Area 3 | Phase 03 · Prompt Injection |
| Area 4 | Phase 06 · Agentic AI Security |
| Area 5 | Phase 11 · Red Teaming & Evals |
| none | Phase 19 · Capstone Projects, revisit Phase 06 for agent depth |

Phase 00 is always recommended reading: its threat-model and rules-of-engagement
lessons are reused by every later lab.

## Report

Print a short report: per-area scores, the explanation for each wrong answer
(one line, with the lesson that teaches it), the starting phase, phases that
can be skimmed, and an hour estimate (about 1 hour per lesson). Then suggest
the next command in the host's syntax: `start-learning` (Codex),
`/start-learning` (Claude Code), or "Use start-learning to build my plan".
