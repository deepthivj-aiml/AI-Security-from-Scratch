# GitHub repository setup

The repository is published at
[`sarvinsusa/AI-Security-from-Scratch`](https://github.com/sarvinsusa/AI-Security-from-Scratch).
GitHub Pages and Discussions are enabled; the Pages site is public.

## Repository profile

- **Description:** Free, hands-on AI security course with runnable Python labs, tests, quizzes, and agent security projects.
- **Topics:** `ai-security`, `llm-security`, `prompt-injection`, `red-teaming`, `mcp`, `agentic-ai`, `owasp-llm`, `mitre-atlas`, `ai-red-teaming`, `course`.
- **Social preview:** still needs a manual upload of [`assets/social-preview.png`](../assets/social-preview.png) under **Settings → General → Social preview**. Recommended image dimensions: 1280 × 640.
- **Discussions:** enabled under **Settings → General → Features → Discussions**. Suggested categories: Announcements, Q&A, and Show and tell.
- **Pages:** enabled with GitHub Actions and deployed at
  [sarvinsusa.github.io/AI-Security-from-Scratch](https://sarvinsusa.github.io/AI-Security-from-Scratch/).
  Each push to `main` republishes the static course.

The issue forms and PR template are in `.github/`. Issue #6, the Phase 03
red-team corpus request, is complete in Lesson 07. The remaining tickets below
are open and labeled `good first issue`:

| Draft title | First acceptance check |
|---|---|
| [Phase 05: add poisoned-document canaries](https://github.com/sarvinsusa/AI-Security-from-Scratch/issues/2) | Detect a synthetic canary at ingestion and retrieval without exposing it in answers. |
| [Phase 05: verify citation provenance](https://github.com/sarvinsusa/AI-Security-from-Scratch/issues/5) | Reject fabricated, unauthorized, or mismatched chunk citations. |
| [Phase 12: evaluate per-stage guardrail failures](https://github.com/sarvinsusa/AI-Security-from-Scratch/issues/1) | Measure false positives, latency, and allowed utility for each guardrail stage. |
| [Phase 12: add bounded audit logging](https://github.com/sarvinsusa/AI-Security-from-Scratch/issues/7) | Bound event size and retention while omitting secrets and raw sensitive prompts. |
| [Phase 12: detect suspicious agent action sequences](https://github.com/sarvinsusa/AI-Security-from-Scratch/issues/9) | Match a small rule set against synthetic traces and test benign controls. |
| [Phase 07: demonstrate a trigger backdoor in a toy classifier](https://github.com/sarvinsusa/AI-Security-from-Scratch/issues/8) | Measure clean accuracy and trigger success on synthetic data. |
| [Phase 11: map red-team coverage by attack family](https://github.com/sarvinsusa/AI-Security-from-Scratch/issues/4) | Report missing families and prevent aggregate scores from hiding gaps. |

## Launch media

The README includes a reproducible terminal demo and a generated roadmap image.
The homepage also has a simulated attack-versus-defense walkthrough and a
first browser-only challenge. For a short animated social post, capture the
interactive authorization or replay playground from the deployed site, then link the demo to the course.
Review the recording for secrets and personally identifying information before
sharing it.

## Post copy drafts

Use only after the repository and course site are public:

- **Show HN:** `Show HN: AI Security from Scratch — offline, hands-on Python labs`
- **Short social post:** “I built a free, local-first AI security course: build the AI foundations, test defenses in toy systems, and run Python labs without API keys or a cloud account. Start with `python3 scripts/quick_demo.py`; course: [verified Pages URL]”
- **Reddit:** Share a short technical demo and disclose that it is your project. Check each community's self-promotion rules first; do not cross-post where prohibited.
- **Awesome lists:** Submit a small PR to relevant AI-security lists with the course description, license, and public repository link.

## First public release

Use the entries in [`CHANGELOG.md`](../CHANGELOG.md) to prepare the first
release after CI and the Pages deployment pass. Share a clear project
description, a screenshot or short demo, and the offline quick-start command.
Do not claim production readiness or complete framework coverage: the roadmap
marks planned topics explicitly.
