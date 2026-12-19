"""Check lesson, curriculum, quiz, test, artifact, and project contracts."""
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = ["docs/en.md", "code/main.py", "code/tests/test_main.py", "quiz.json"]
SECTIONS = [
    "## The Problem",
    "## The Concept",
    "## Build It",
    "## Prove It",
    "## Use It",
    "## Exercises",
    "## What This Does Not Protect",
]
METADATA = {
    "path", "type", "timeMinutes", "languages", "prerequisites",
    "tags", "objectives", "exercises",
}


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError) as error:
        raise ValueError(f"{path.relative_to(ROOT)}: {error}") from error


def check_lesson(lesson, metadata):
    errors = [f"missing {item}" for item in REQUIRED if not (lesson / item).is_file()]
    if not list(lesson.glob("outputs/skill-*.md")):
        errors.append("missing outputs/skill-*.md")
    doc = lesson / "docs/en.md"
    if doc.is_file():
        text = doc.read_text(encoding="utf-8")
        errors += [f"docs/en.md missing {section}" for section in SECTIONS if section not in text]
    quiz = lesson / "quiz.json"
    if quiz.is_file():
        try:
            questions = read_json(quiz)
            if len(questions) != 6:
                errors.append(f"quiz.json must contain 6 questions, found {len(questions)}")
            seen = set()
            for question in questions:
                prompt = question.get("question")
                options = question.get("options")
                answer = question.get("answer")
                if not prompt or prompt in seen:
                    errors.append("quiz question is empty or duplicated")
                seen.add(prompt)
                if not isinstance(options, list) or len(options) < 2:
                    errors.append("quiz question needs at least two options")
                elif isinstance(answer, bool) or not isinstance(answer, int) or answer not in range(len(options)):
                    errors.append("quiz answer is not a valid option index")
        except (AttributeError, TypeError, ValueError) as error:
            errors.append(f"quiz.json malformed: {error}")
    tests = lesson / "code/tests/test_main.py"
    if tests.is_file():
        count = len(re.findall(r"^\s*def test_", tests.read_text(encoding="utf-8"), re.M))
        if count < 5:
            errors.append(f"code/tests/test_main.py needs 5 tests, found {count}")
    if not metadata:
        return [*errors, "missing curriculum.json metadata"]
    missing = METADATA - set(metadata)
    if missing:
        errors.append(f"metadata missing: {', '.join(sorted(missing))}")
    if not isinstance(metadata.get("timeMinutes"), int) or metadata.get("timeMinutes", 0) <= 0:
        errors.append("metadata timeMinutes must be positive")
    for key in ("languages", "prerequisites", "tags", "objectives", "exercises"):
        if not isinstance(metadata.get(key), list):
            errors.append(f"metadata {key} must be an array")
    if len(metadata.get("objectives", [])) < 3:
        errors.append("metadata needs at least 3 objectives")
    if len(metadata.get("exercises", [])) < 3:
        errors.append("metadata needs at least 3 exercises")
    return errors


def check_project(root, data):
    errors = []
    required = {"id", "title", "summary", "languages", "stages", "prerequisites"}
    missing = required - set(data)
    if missing:
        errors.append(f"manifest missing: {', '.join(sorted(missing))}")
    if data.get("id") != root.name:
        errors.append("manifest id must match directory")
    if not (root / "starter").is_dir() or not (root / "solution").is_dir():
        errors.append("starter and solution directories are required")
    stage_ids = set()
    for stage in data.get("stages", []):
        stage_id = stage.get("id")
        if not stage_id or stage_id in stage_ids:
            errors.append(f"invalid or duplicate stage id: {stage_id!r}")
            continue
        stage_ids.add(stage_id)
        directory = root / "stages" / stage_id
        for name in ("docs/en.md", "tests"):
            if not (directory / name).exists():
                errors.append(f"stage {stage_id} missing {name}")
    if len(stage_ids) < 3:
        errors.append("project needs at least 3 stages")
    return errors


def main():
    curriculum = read_json(ROOT / "curriculum.json")
    items = curriculum.get("lessons", [])
    by_path = {item.get("path"): item for item in items}
    lessons = sorted(path for path in ROOT.glob("phases/*/*") if path.is_dir())
    expected = {lesson.relative_to(ROOT).as_posix() for lesson in lessons}
    bad = 0
    if set(by_path) != expected:
        bad += 1
        print("FAIL  curriculum.json")
        print(f"      - missing: {sorted(expected - set(by_path))}")
        print(f"      - extra: {sorted(set(by_path) - expected)}")
    roadmap = (ROOT / "ROADMAP.md").read_text(encoding="utf-8")
    complete = {
        (match.group(1), item.group(1))
        for match in re.finditer(r"^## Phase (\d\d) .+?\n((?:- .+\n)+)", roadmap, re.M)
        for line in [match.group(2)]
        for item in re.finditer(r"^- ✅ (\d\d) ", line, re.M)
    }
    for lesson in lessons:
        errors = check_lesson(lesson, by_path.get(lesson.relative_to(ROOT).as_posix()))
        phase_lesson = (lesson.parent.name[:2], lesson.name[:2])
        if phase_lesson not in complete:
            errors.append("lesson is not marked complete in ROADMAP.md")
        if errors:
            bad += 1
            print(f"FAIL  {lesson.relative_to(ROOT)}")
            for error in errors:
                print(f"      - {error}")
    projects = sorted(path for path in (ROOT / "projects").glob("*") if path.is_dir() and (path / "project.json").is_file())
    for project in projects:
        errors = check_project(project, read_json(project / "project.json"))
        if errors:
            bad += 1
            print(f"FAIL  {project.relative_to(ROOT)}")
            for error in errors:
                print(f"      - {error}")
    print(f"{len(lessons) - sum(1 for lesson in lessons if check_lesson(lesson, by_path.get(lesson.relative_to(ROOT).as_posix())))}/{len(lessons)} lessons well-formed")
    print(f"{len(projects) - sum(bool(check_project(project, read_json(project / 'project.json'))) for project in projects)}/{len(projects)} projects well-formed")
    return 1 if bad else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except ValueError as error:
        print(f"FAIL  {error}")
        sys.exit(1)
