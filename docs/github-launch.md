# GitHub repository setup

The repository is prepared for the `kababstorylko/AI-security-from-scratch`
destination. This workspace has no Git remote, so these account-level steps
must be completed after the public repository is created.

## Repository profile

- **Description:** Free, hands-on AI security course with runnable Python labs, tests, quizzes, and agent security projects.
- **Topics:** `ai-security`, `llm-security`, `prompt-injection`, `red-teaming`, `mcp`, `agentic-ai`, `owasp-llm`, `mitre-atlas`, `ai-red-teaming`, `course`.
- **Social preview:** upload [`assets/social-preview.png`](../assets/social-preview.png) under **Settings → General → Social preview**. Recommended image dimensions: 1280 × 640.
- **Discussions:** enable under **Settings → General → Features → Discussions**. Suggested categories: Announcements, Q&A, and Show and tell.
- **Pages:** enable **Settings → Pages → Build and deployment → GitHub Actions**. The workflow at `.github/workflows/pages.yml` publishes the static site to `https://kababstorylko.github.io/AI-security-from-scratch/`.

The issue forms and PR template are in `.github/`. After the repository exists,
create these 12 good-first-issue tickets and label each `good first issue`.
These are drafts only; this checkout cannot open issues until it has a remote:

| Draft title | First acceptance check |
|---|---|
| Phase 03: add an indirect-injection document lab | Mark retrieved instructions as untrusted and test that tool authorization remains external. |
| Phase 03: compare delimiter escaping strategies | Show that a hostile chunk cannot close its own data boundary. |
| Phase 03: separate model planning from tool capabilities | Deny a proposal when its server-side capability is absent. |
| Phase 03: add a prompt-injection red-team corpus | Include attack families and benign controls with reproducible labels. |
| Phase 05: add poisoned-document canaries | Detect a synthetic canary at ingestion and retrieval without exposing it in answers. |
| Phase 05: verify citation provenance | Reject fabricated, unauthorized, or mismatched chunk citations. |
| Phase 06: record evidence for agent tool actions | Link each synthetic action to principal, policy decision, and approval receipt. |
| Phase 12: build an input/output guardrail pipeline | Test normalization, policy checks, output validation, and fail-closed behavior. |
| Phase 12: add bounded audit logging | Bound event size and retention while omitting secrets and raw sensitive prompts. |
| Phase 12: detect suspicious agent action sequences | Match a small rule set against synthetic traces and test benign controls. |
| Phase 07: demonstrate a trigger backdoor in a toy classifier | Measure clean accuracy and trigger success on synthetic data. |
| Phase 11: map red-team coverage by attack family | Report missing families and prevent aggregate scores from hiding gaps. |

## Launch media

The README includes a reproducible terminal demo and a generated roadmap image.
For a short animated social post, capture the interactive authorization or
replay playground from the deployed site, then link the demo to the course.
Review the recording for secrets and personally identifying information before
sharing it.

## Post copy drafts

Use only after the repository and course site are public:

- **Show HN:** `Show HN: AI Security from Scratch — offline, hands-on Python labs`
- **Short social post:** “I built a free, local-first AI security course: build the AI foundations, attack toy systems, and test the defenses. 36 runnable lessons, no API keys or cloud account. Start with `python3 scripts/quick_demo.py`; course: https://kababstorylko.github.io/AI-security-from-scratch/”
- **Reddit:** Share a short technical demo and disclose that it is your project. Check each community's self-promotion rules first; do not cross-post where prohibited.
- **Awesome lists:** Submit a small PR to relevant AI-security lists with the course description, license, and public repository link.

## First public release

Use the entries in [`CHANGELOG.md`](../CHANGELOG.md) to prepare the first
release after CI and the Pages deployment pass. Share a clear project
description, a screenshot or short demo, and the offline quick-start command.
Do not claim production readiness or complete framework coverage: the roadmap
marks planned topics explicitly.
