"""Build the checked course/search index consumed by the local website."""
import argparse
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "curriculum.json"
ROADMAP = ROOT / "ROADMAP.md"
OUTPUT = ROOT / "site" / "data.json"


def section_paragraph(text, heading):
    match = re.search(rf"^## {re.escape(heading)}\s*\n\n(.+?)(?:\n\n|$)", text, re.M)
    return re.sub(r"[`*]", "", match.group(1)).strip() if match else ""


def metadata():
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def roadmap():
    phases = []
    current = None
    for line in ROADMAP.read_text(encoding="utf-8").splitlines():
        heading = re.fullmatch(r"## Phase (\d\d) · (.+)", line)
        if heading:
            current = {"number": heading.group(1), "title": heading.group(2), "lessons": []}
            phases.append(current)
            continue
        item = re.fullmatch(r"- (✅|🚧|⬜) (\d\d) (.+)", line)
        if current and item:
            current["lessons"].append({
                "status": {"✅": "complete", "🚧": "in-progress", "⬜": "planned"}[item.group(1)],
                "number": item.group(2),
                "title": item.group(3),
            })
    return phases


def build():
    manifest = metadata()
    lessons = []
    search = []
    for item in manifest["lessons"]:
        folder = ROOT / item["path"]
        doc = folder / "docs/en.md"
        source = doc.read_text(encoding="utf-8")
        title = source.partition("\n")[0].removeprefix("# ")
        phase = folder.parent.name[:2]
        url = f"/learn/{folder.parent.name[3:]}/{folder.name[3:]}"
        quiz = json.loads((folder / "quiz.json").read_text(encoding="utf-8"))
        tests = len(re.findall(r"^\s*def test_", (folder / "code/tests/test_main.py").read_text(encoding="utf-8"), re.M))
        outputs = [path.relative_to(ROOT).as_posix() for path in sorted(folder.glob("outputs/skill-*.md"))]
        headings = [match.group(1) for match in re.finditer(r"^## (.+)$", source, re.M)]
        lesson = {
            **item,
            "title": title,
            "phase": phase,
            "url": url,
            "summary": section_paragraph(source, "The Problem"),
            "headings": headings,
            "quizCount": len(quiz),
            "testCount": tests,
            "outputs": outputs,
            "status": "complete",
        }
        lessons.append(lesson)
        search.append({
            "kind": "lesson",
            "title": title,
            "url": url,
            "phase": phase,
            "tags": item["tags"],
            "text": source,
        })
    projects = []
    for manifest_file in sorted(ROOT.glob("projects/*/project.json")):
        data = json.loads(manifest_file.read_text(encoding="utf-8"))
        project = {**data, "url": f"/projects/{data['id']}"}
        projects.append(project)
        search.append({
            "kind": "project",
            "title": data["title"],
            "url": project["url"],
            "phase": None,
            "tags": data["languages"] + ["project", "security-engineering"],
            "text": (manifest_file.parent / "README.md").read_text(encoding="utf-8"),
        })
    return json.dumps({
        "schema": 1,
        "phases": roadmap(),
        "lessons": lessons,
        "projects": projects,
        "search": search,
    }, indent=2, ensure_ascii=False) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    generated = build()
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_text(encoding="utf-8") != generated:
            raise SystemExit("site/data.json is stale; run python3 scripts/build_site_data.py")
        data = json.loads(generated)
        print(f"Site data is current ({len(data['lessons'])} lessons, {len(data['projects'])} projects)")
        return
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(generated, encoding="utf-8")
    print(f"Wrote {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, json.JSONDecodeError, KeyError, TypeError) as error:
        raise SystemExit(f"cannot build site data: {error}") from error
