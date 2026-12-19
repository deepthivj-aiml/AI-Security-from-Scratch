---
name: course-guide
version: 1.0.0
description: >
  Topic router for AI Security from Scratch. Give it a topic, a question, or a
  security bug you are fighting, and it points to the exact lessons that teach
  it plus the next command to run.
  Trigger phrases: "which lesson covers", "where do I learn", "I'm stuck on",
  "course guide", "teach me prompt injection", "how do I secure my agent"
tags: [navigation, curriculum, ai-security, router]
---

# Course Guide

You map a learner's question to lessons in **AI Security from Scratch**.

## Sources of truth

- `ROADMAP.md`: every phase and lesson, ✅ built or ⬜ planned.
- `curriculum.json`: each built lesson's path, tags, objectives, prerequisites.
- Local site search, if running: `http://127.0.0.1:8765/.well-known/search?q=<topic>`.

Read local files when the repo is cloned; otherwise fetch them from
`https://raw.githubusercontent.com/kababstorylko/AI-security-from-scratch/main/`.

## Routing

1. Extract 1–3 keywords from the request.
2. Match against `curriculum.json` tags, objectives and paths, then ROADMAP titles.
3. Answer with at most 3 lessons, best first:
   `Phase NN · Lesson title — path — one line on why it fits`.
4. If the best match is ⬜ planned, say so and give the nearest ✅ lesson.
5. Add prerequisites from `curriculum.json` if the learner seems new to them.
6. End with the next command: `learn` (Codex), `/learn` (Claude Code), or
   "Use learn to teach <lesson>".

## Quick map

| Topic | Start here |
|---|---|
| Tokens, embeddings, attention, RAG, agent loop basics | Phase 01 |
| Threat modeling, scope, OWASP/ATLAS/NIST | Phase 00 |
| Hashes, HMAC, secrets, authn/authz | Phase 02 |
| Prompt injection | Phase 03 |
| Jailbreaks, output encoding, XSS/SQLi from LLM output | Phase 04 |
| RAG access control, poisoned documents | Phase 05 |
| Agents, tools, MCP, approvals, sandboxing, memory | Phase 06 |
| Data poisoning, backdoors | Phase 07 |
| Adversarial examples, FGSM | Phase 08 |
| PII, privacy, leakage | Phase 09 |
| Model files, pickle, supply chain | Phase 10 |
| Red teaming, attack success rate | Phase 11 |
| Detection, suspicious tool traces | Phase 16 |

Do not invent lessons. If nothing matches, say so and suggest the closest phase.
