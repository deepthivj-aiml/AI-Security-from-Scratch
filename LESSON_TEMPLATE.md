# Lesson Template

Copy the standard lesson structure:

```text
NN-lesson-name/
├── docs/en.md
├── code/main.py
├── code/tests/test_main.py
├── outputs/skill-*.md
└── quiz.json
```

## Documentation

```markdown
# Lesson title

> One sentence that states the security idea.

**Type:** Build
**Languages:** Python
**Prerequisites:** Links to prior lessons
**Time:** ~60 minutes

## Learning Objectives

- Three observable skills, not topics.

## The Problem

Describe one concrete failure and its affected assets.

## The Concept

Build the mental model before the code.

## Build It

Implement the smallest safe version. Separate attacker input from
application-owned policy and use deterministic fixtures.

## Prove It

Run the tests and explain what the denied and allowed cases establish.

## Use It

Name the production controls that use the same mechanism.

## Exercises

1. Modify the example.
2. Add a new attacker case.
3. State one production gap.

## What This Does Not Protect

State the boundary honestly.
```

## Code

- Standard library first.
- Five or more focused tests per lesson.
- Test both allowed and blocked behavior.
- Fail closed on malformed or unknown input.
- Never place credentials, live targets, or destructive actions in a lab.

## Quiz

Use a JSON array of `{question, options, answer}`. Prefer questions that
distinguish a correct security property from a convincing shortcut.
