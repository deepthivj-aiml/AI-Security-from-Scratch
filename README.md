# AI Security from Scratch

Attack AI systems, then build the defenses yourself. Test them, measure what slips through, and keep the code.

Free, open source, MIT. Every lab runs locally with **Python 3.10+ and the standard library only**. No API keys, no GPUs, no cloud accounts.

> 14 phases. 11 lessons implemented so far, with more listed in the [roadmap](ROADMAP.md).

## Why build it from scratch

A security product call hides the part that fails. When an agent leaks data through a tool or a filter misses a paraphrased injection, the person who wrote the small version knows where to look. Each lesson has you build that small version, attack it, and measure it. Then it shows where production tools do the same work and what they still miss.

### One lesson, four steps

1. **The problem**: a concrete failure, such as an agent issuing a refund because a support ticket told it to.
2. **Build it**: the attack *and* the defense in stdlib Python.
3. **Prove it**: tests that check both blocked and allowed behavior.
4. **Ship it**: an `outputs/skill-*.md` file you can drop into your coding agent or security review.

## Lesson layout

```
phases/NN-phase/NN-lesson/
├── docs/en.md            # the lesson
├── code/main.py          # attack + defense, stdlib only
├── code/tests/test_main.py
├── outputs/skill-*.md    # reusable artifact
└── quiz.json             # self-check questions
```

## Contents

| # | Phase | Implemented lessons |
|---|-------|---------------------|
| 00 | Setup & Threat Modeling | [01 Threat model an AI app](phases/00-setup-and-threat-modeling/01-threat-model-an-ai-app/docs/en.md) |
| 01 | Security Foundations for AI | [01 Integrity with hashes and HMAC](phases/01-security-foundations/01-integrity-hashes-and-hmac/docs/en.md) |
| 02 | Prompt Injection | [01 Anatomy of prompt injection](phases/02-prompt-injection/01-anatomy-of-prompt-injection/docs/en.md) · [02 Detectors and their limits](phases/02-prompt-injection/02-injection-detectors-and-their-limits/docs/en.md) |
| 03 | Jailbreaks & Output Safety | planned |
| 04 | RAG Security | [01 Permission-aware retrieval](phases/04-rag-security/01-permission-aware-retrieval/docs/en.md) |
| 05 | Agents, Tools & MCP | [01 Tool call firewall](phases/05-agents-tools-and-mcp/01-tool-call-firewall/docs/en.md) |
| 06 | Data Poisoning & Backdoors | [01 Label-flip poisoning](phases/06-data-poisoning-and-backdoors/01-label-flip-poisoning/docs/en.md) |
| 07 | Adversarial ML | [01 FGSM from scratch](phases/07-adversarial-ml/01-fgsm-from-scratch/docs/en.md) |
| 08 | Privacy & Data Leakage | [01 PII redaction](phases/08-privacy-and-data-leakage/01-pii-redaction/docs/en.md) |
| 09 | Model Supply Chain | [01 Safe model loading](phases/09-model-supply-chain/01-safe-model-loading/docs/en.md) |
| 10 | Red Teaming & Evals | [01 Attack success rate harness](phases/10-red-teaming-and-evals/01-attack-success-rate-harness/docs/en.md) |
| 11 | Guardrails & Monitoring | planned |
| 12 | Governance & Compliance | planned |
| 13 | Capstone Projects | planned |

The full lesson list is in [ROADMAP.md](ROADMAP.md).

## Local setup

```bash
git clone https://github.com/<you>/AI-security-from-scratch
cd AI-security-from-scratch
python3 scripts/run_tests.py          # run every lesson's tests
python3 scripts/check_structure.py    # verify lesson layout
python3 phases/05-agents-tools-and-mcp/01-tool-call-firewall/code/main.py   # run one demo
```

## Learning paths

| Route | Start with |
|---|---|
| App security for LLM builders | 00 → 02 → 04 → 05 → 11 |
| ML security / adversarial ML | 00 → 01 → 06 → 07 → 08 |
| Red teaming | 00 → 02 → 03 → 10 |

## Ethics

The attacks here run only against toy systems in this repo. Use them only against systems you own or are explicitly authorized to test.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Pick an unchecked lesson from the [roadmap](ROADMAP.md).

## Credits

Format inspired by [AI Engineering from Scratch](https://github.com/rohitg00/ai-engineering-from-scratch) (MIT). All lesson content here is original.

## License

[MIT](LICENSE)
