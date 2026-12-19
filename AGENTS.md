# AGENTS.md

Operating manual for contributors and AI agents working in this repo. The
lessons are the product; these rules keep them consistent.

## Philosophy

Build the AI mechanism, attack it, defend it, measure it — in stdlib Python
before any framework. Phase 01 builds tokenizers, embeddings, a neural net,
attention, RAG and an agent loop by hand so every later attack has a concrete
target. Each lesson ships a reusable artifact (`outputs/skill-*.md`).

## Layout

```
phases/NN-phase-slug/NN-lesson-slug/
  docs/en.md               # The Problem → The Concept → Build It → Hands-On Lab →
                           # Prove It → Use It → Exercises → What This Does Not Protect
  code/main.py             # stdlib only, deterministic, runs in seconds
  code/tests/test_main.py  # >= 5 unittest cases, blocked AND allowed behaviour
  quiz.json                # exactly 6 questions
  outputs/skill-*.md       # reusable checklist / agent skill
curriculum.json            # lesson metadata (objectives, exercises, prerequisites)
ROADMAP.md                 # phase titles + ✅/⬜ status; source of truth for the site
skills/                    # course tutor skills: find-your-level, start-learning, learn, course-guide
projects/                  # staged graded projects
site/, scripts/            # generated index, local course server, checks
```

## Adding a lesson

1. Pick a ⬜ item in `ROADMAP.md`; create its folder with the layout above.
2. Every Hands-On Lab step must be run; paste the real output.
3. Add the `curriculum.json` entry and flip the item to ✅.
4. Regenerate: `python3 scripts/build_site_data.py && python3 scripts/build_outputs.py`.
5. `python3 scripts/verify.py` must print "All repository checks passed."

## Rules

- No third-party packages in lessons, no network, no API keys.
- Attacks target only toy systems inside the lesson.
- Cross-reference other phases by number as listed in `ROADMAP.md`.
- Do not hand-edit `site/data.json` or `outputs/index.json`; they are generated.

## Tutor skills

```bash
npx skills add kababstorylko/AI-security-from-scratch
```

Then `find-your-level` → `start-learning` → `learn` (prefix `/` in Claude Code).
`course-guide` routes any topic to the right lesson.
