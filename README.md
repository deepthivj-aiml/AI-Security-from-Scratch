# AI Security from Scratch

[![CI](https://github.com/sarvinsusa/AI-Security-from-Scratch/actions/workflows/ci.yml/badge.svg)](https://github.com/sarvinsusa/AI-Security-from-Scratch/actions/workflows/ci.yml)
[![MIT License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue)
![No API keys](https://img.shields.io/badge/API%20keys-none-brightgreen)
![43 complete lessons](https://img.shields.io/badge/lessons-43%20complete-2848ce)

**Build the AI. Attack the boundaries. Prove the defenses.**

A free, hands-on AI security curriculum: threat-model AI systems, build
foundations and defenses in Python, test attack paths, and understand what
still fails. Labs are deterministic, run locally with the Python standard
library, and need no API keys, cloud accounts, or GPU.

![Five-second demo: a simulated prompt-injection proposal is blocked while a safe read is allowed](assets/quick-demo.gif)

> **Try it in 30 seconds**
>
> ```bash
> python3 scripts/quick_demo.py
> ```
>
> The demo shows a toy agent proposing a delete after a malicious ticket, the
> tool firewall blocking it, and an authorized read still succeeding. All
> effects are simulated; no file, model, network, or external tool is touched.

## Run the interactive course locally

- **[Open the interactive course online](https://sarvinsusa.github.io/AI-Security-from-Scratch/)** on GitHub Pages.
- **[Run the course locally](docs/local-development.md)** to access lessons, quizzes, search, progress tracking, and interactive playgrounds.
- **[Browse the 20-phase roadmap](assets/roadmap.svg)** — completed lesson counts and planned topics.

The static site does not execute repository code on GitHub Pages; its fixed
playgrounds are precomputed, while local labs and tests run from the clone.
The course is designed to work locally without an API key. An optional
[localhost Ollama demo](docs/local-development.md#optional-local-model-demo)
lets learners compare model behavior while keeping tool execution simulated.

## Who this is for

| If you are… | Start here |
|---|---|
| New to AI engineering | Phase 00 → Phase 01 |
| Securing LLM apps, RAG, or agents | Phase 00 → Phases 02–06 |
| Working on ML privacy, robustness, or supply chain | Phases 07–10 |
| Building red-team tests or detections | Phases 11–12 and 16 |

## What makes this course different

| Approach | What you get |
|---|---|
| This course | Original, runnable Python security labs; deterministic tests; staged projects; no provider account required |
| Documentation-only material | Concepts and references, but you assemble and run the test harness yourself |
| Hosted practice platforms | A managed environment, often with account or network requirements; this project instead keeps its core labs local and inspectable |

The local labs are intentionally small teaching models, not production
penetration tests. The roadmap marks planned topics clearly, and each lesson
states what its defense does **not** protect.

## Curriculum

There are **43 complete lessons** across a 20-phase roadmap, including a
dedicated AI Engineering Foundations phase: tokenizers, embeddings, a neural
network, attention, RAG, and an agent loop. Security topics span prompt
injection, authorization, MCP and tool boundaries, RAG, poisoning, adversarial
ML, privacy, supply chain, red teaming, and detection. Planned lessons are
clearly marked in the [roadmap](ROADMAP.md).

![Visual roadmap showing lesson implementation status](assets/roadmap.svg)

Each lesson provides:

1. A concrete failure mode and architecture context.
2. A runnable lab that builds the attack and the defense.
3. Tests proving blocked **and** allowed behavior.
4. A six-question quiz and a reusable security checklist.

## Standards crosswalk

This curated mapping is a learning aid, not a claim of exhaustive compliance.
The [Phase 00 crosswalk lesson](phases/00-setup-and-threat-modeling/03-map-risks-to-owasp-nist-atlas/docs/en.md)
records the versions and the selected identifiers in
[frameworks.json](phases/00-setup-and-threat-modeling/03-map-risks-to-owasp-nist-atlas/code/frameworks.json).
Verify identifiers against the upstream frameworks before using them in
assurance or compliance work.

| Risk area | OWASP LLM Top 10 (2025) | MITRE ATLAS technique |
|---|---|---|
| Direct prompt injection | LLM01 | AML.T0051.000 |
| Indirect prompt injection | LLM01 | AML.T0051.001 |
| Jailbreak | LLM01 | AML.T0054 |
| System-prompt extraction | LLM07 | AML.T0056 |
| Sensitive data leakage | LLM02 | AML.T0057 |
| AI supply-chain compromise | LLM03 | AML.T0010 |
| Training-data poisoning | LLM04 | AML.T0020 |
| RAG poisoning | LLM04, LLM08 | AML.T0070 |
| Excessive agency / tool misuse | LLM06 | AML.T0053 |
| Unbounded consumption / cost abuse | LLM10 | AML.T0034, AML.T0029 |
| Unsafe output handling | LLM05 | See crosswalk; no technique asserted here |
| Vector and embedding weaknesses | LLM08 | AML.T0057 |

## Projects and learning paths

Four staged projects include a tool-call firewall, MCP policy gateway, secure
RAG gateway, and secure agent capstone. Their graders support disposable learner
workspaces; optional container grading disables networking and limits access.

Start with the five-second animated demo above, or run the same safe,
deterministic scenario:

```bash
python3 scripts/quick_demo.py
```

Suggested starts:

- **New to AI engineering:** Phase 00 → 01.
- **LLM application security:** Phase 00 → 01 → 02 → 03 → 05 → 06.
- **ML security:** Phase 00 → 01 → 02 → 07 → 08 → 09.
- **Red teaming:** Phase 00 → 03 → 04 → 11.

See [Projects](projects/) and [course tutor skills](skills/).

## Contributing

Run `python3 scripts/verify.py` before opening a PR (see the
[local setup](docs/local-development.md) for site-test dependencies). Lessons
use synthetic targets only; follow the [contribution guide](CONTRIBUTING.md) and
[Code of Conduct](CODE_OF_CONDUCT.md). Report vulnerabilities privately as
described in [SECURITY.md](SECURITY.md).

Inspired by the structure of
[AI Engineering from Scratch](https://github.com/rohitg00/ai-engineering-from-scratch).
All lesson content here is original.

## License

[MIT](LICENSE)
