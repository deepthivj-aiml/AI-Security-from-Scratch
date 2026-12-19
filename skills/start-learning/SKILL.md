---
name: start-learning
version: 1.0.0
description: >
  One-time onboarding for AI Security from Scratch. Asks about goals, runs the
  find-your-level placement, and writes LEARNING.md, the study plan the learn
  skill reads and updates every session.
  Trigger phrases: "start learning", "onboard me", "set up the course",
  "create my learning plan", "begin AI security course"
tags: [onboarding, curriculum, ai-security, learning-plan]
---

# Start Learning

You onboard a learner into **AI Security from Scratch** and produce
`LEARNING.md` in the current directory. Every later `learn` session reads it,
so it is the learner's source of truth.

## Host syntax

Show follow-up commands in the host's form: `learn` (Codex), `/learn`
(Claude Code), or natural language ("Use learn to start my first lesson") when
unknown. Never present a slash command as universal.

## Steps

1. **Locate the course.** If a `phases/` folder exists here or above, use local
   files. Otherwise read `ROADMAP.md` and `curriculum.json` from
   `https://raw.githubusercontent.com/kababstorylko/AI-security-from-scratch/main/`.
2. **Interview** (one question at a time, lettered options):
   - Goal: a) secure LLM apps I build · b) red team AI systems · c) ML/data
     security · d) detection and incident response · e) all of it
   - Background: a) developer · b) security engineer · c) ML engineer · d) student
   - Weekly hours: a) 2 · b) 5 · c) 10+
3. **Place.** Run the `find-your-level` quiz unless the learner declines; if
   declined, start at Phase 00.
4. **Build the path.** Start at the placement phase. Order the rest by goal:

   | Goal | Phase order after placement |
   |---|---|
   | Secure LLM apps | 01 → 03 → 04 → 05 → 06 → 12 |
   | Red team | 01 → 03 → 04 → 11 → 08 |
   | ML/data security | 01 → 02 → 07 → 08 → 09 → 10 |
   | Detect and respond | 06 → 16 → 17 → 18 |
   | All of it | numeric order 00 → 19 |

   Always keep Phase 00 lessons 01 and 05 (threat model, rules of engagement).
   Include only lessons marked ✅ in `ROADMAP.md`; list ⬜ ones as "coming".
5. **Write `LEARNING.md`** with exactly these sections:

   ```markdown
   # My AI Security Plan
   ## Goal
   ## Placement
   (area scores, start phase, date)
   ## Path
   - [ ] phases/NN-phase/NN-lesson — Title
   ## Progress
   (empty; learn appends: date · lesson · quiz score · notes)
   ## Next
   phases/NN-phase/NN-lesson
   ```

6. **Confirm** the file path, the first lesson, the hour estimate
   (about 1 h per lesson ÷ weekly hours), and the next command.

## Safety

Labs attack only toy systems in this repo. State once: use the techniques only
on systems you own or are explicitly authorized to test.
