"""Check that every lesson follows the standard layout."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = ["docs/en.md", "code/main.py", "code/tests/test_main.py", "quiz.json"]
SECTIONS = ["## The Problem", "## Build It", "## Prove It", "## Use It", "## What This Does Not Protect"]


def check(lesson):
    errors = [f"missing {f}" for f in REQUIRED if not (lesson / f).is_file()]
    if not list(lesson.glob("outputs/skill-*.md")):
        errors.append("missing outputs/skill-*.md")
    doc = lesson / "docs/en.md"
    if doc.is_file():
        text = doc.read_text()
        errors += [f"docs/en.md missing section {s!r}" for s in SECTIONS if s not in text]
    quiz = lesson / "quiz.json"
    if quiz.is_file():
        try:
            for q in json.loads(quiz.read_text()):
                if q["answer"] not in range(len(q["options"])) or not q["question"]:
                    errors.append("quiz.json has an invalid entry")
        except (ValueError, KeyError, TypeError):
            errors.append("quiz.json is malformed")
    return errors


def main():
    lessons = sorted(p for p in ROOT.glob("phases/*/*") if p.is_dir())
    bad = 0
    for lesson in lessons:
        errors = check(lesson)
        if errors:
            bad += 1
            print(f"FAIL  {lesson.relative_to(ROOT)}")
            for e in errors:
                print(f"      - {e}")
    print(f"{len(lessons) - bad}/{len(lessons)} lessons well-formed")
    return 1 if bad or not lessons else 0


if __name__ == "__main__":
    sys.exit(main())
